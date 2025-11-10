<template>
  <div class="forecasts-section">
    <h2>Forecasts</h2>
    <div class="forecast-baselines">
      <div class="baseline-card baseline-card--wide">
        <div class="forecast-title-row">
          <span class="forecast-title">Attendance Trend Line</span>
        </div>
        <div class="forecast-chart-large" style="margin-bottom:0;">
          <canvas ref="attendanceCanvas"></canvas>
        </div>
        <div class="baseline-info-row" style="margin-top:0.3rem;">
          <span class="baseline-label-small">Current Baseline:</span>
          <span class="baseline-value-small">{{ attendanceBaseline }}</span>
          <span class="baseline-label-tiny">(Avg. turnout in WKND Service)</span>
        </div>
      </div>
      <div class="baseline-card-group">
        <div class="baseline-card baseline-card--narrow">
          <h4>Active D-Groups</h4>
          <div class="baseline-value">{{ dgroupBaseline }}</div>
          <div class="baseline-label">Current active D-Groups</div>
        </div>
        <div class="baseline-card baseline-card--narrow">
          <h4>Volunteer Count</h4>
          <div class="baseline-value">{{ volunteerBaseline }}</div>
          <div class="baseline-label">Avg. volunteers needed/available per event</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, nextTick, onBeforeUnmount } from 'vue'
import Chart from 'chart.js/auto'
import { useEventsStore } from '../stores/events.js'
import { useAttendanceStore } from '../stores/attendance.js'
import { useMembersStore } from '../stores/members.js'

// Use environment variable (Vite) for ML API base URL
const ML_API_BASE = import.meta.env.VITE_ML_API_URL || 'http://localhost:8000'

const eventsStore = useEventsStore()
const attendanceStore = useAttendanceStore()
const membersStore = useMembersStore()

const attendanceBaseline = ref(0)
const dgroupBaseline = ref(0)
const volunteerBaseline = ref(0)

const attendanceLabels = ref([])
const attendanceForecast = ref([])
const attendanceLower = ref([])
const attendanceUpper = ref([])

const attendanceCanvas = ref(null)
let chartInstance = null

// Simple request timeout helper
async function fetchWithTimeout(resource, options = {}) {
  const { timeout = 8000 } = options
  const controller = new AbortController()
  const id = setTimeout(() => controller.abort(), timeout)
  try {
    const res = await fetch(resource, { ...options, signal: controller.signal })
    clearTimeout(id)
    return res
  } catch (err) {
    clearTimeout(id)
    throw err
  }
}

// Build history from events + attendance
function buildHistory() {
  const events = (eventsStore.events || []).slice().reverse()
  const attendance = attendanceStore.allAttendance || []
  const history = events
    .map(ev => {
      // ensure date in YYYY-MM-DD (ISO date)
      const d = ev.date || ev.startTime || ev.createdAt
      let isoDate = null
      try {
        isoDate = new Date(d).toISOString().slice(0, 10)
      } catch (e) {
        isoDate = d
      }
      const count = attendance.filter(a => a.eventId === ev.id).length
      if (!isoDate) return null // skip if date is invalid
      return { date: isoDate, attendance: count }
    })
    .filter(r => r) // remove nulls
    .filter(r => r && r.attendance !== undefined)
    .filter(r => r.attendance > 0) // only use events with attendance > 0
    .slice(0, 30) // limit to last 30 points
  return history
}

let fetchTimer = null
async function fetchForecast(periods = 6) {
  // Don't call until we have data
  if (!eventsStore.events?.length || !attendanceStore.allAttendance?.length) return

  // debounce multiple store updates
  if (fetchTimer) clearTimeout(fetchTimer)
  fetchTimer = setTimeout(async () => {
    const history = buildHistory()
    if (!history.length) return
    const url = `${ML_API_BASE}/api/forecasts/attendance?periods=${periods}`
    try {
      const res = await fetchWithTimeout(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ records: history }),
        timeout: 10000
      })
      if (!res.ok) throw new Error(`Forecast API returned ${res.status}`)
      const data = await res.json()
      attendanceLabels.value = data.labels ?? []
      attendanceForecast.value = data.predicted ?? []
      attendanceLower.value = data.lower ?? []
      attendanceUpper.value = data.upper ?? []
      renderChart()
    } catch (err) {
      // fallback: small-sample heuristic using recent event attendance
      console.warn('Forecast fetch failed, using fallback', err)
      const events = eventsStore.events?.slice(0, 6).reverse() || []
      attendanceLabels.value = events.map(e => e.name || e.date)
      attendanceForecast.value = events.map(e =>
        attendanceStore.allAttendance.filter(a => a.eventId === e.id).length
      )
      attendanceLower.value = attendanceForecast.value.slice()
      attendanceUpper.value = attendanceForecast.value.slice()
      renderChart()
    }
  }, 250)
}

function computeBaselines() {
  const events = (eventsStore.events || []).slice(0, 10)
  if (events.length) {
    const totals = events.map(e => (attendanceStore.allAttendance || []).filter(a => a.eventId === e.id).length)
    attendanceBaseline.value = Math.round(totals.reduce((s, n) => s + n, 0) / totals.length)
  } else {
    attendanceBaseline.value = 0
  }
  dgroupBaseline.value = 0 // No leaders store, set to 0 or adjust as needed

  if (events.length) {
    const totals = events.map(event => {
      const attendees = (attendanceStore.allAttendance || []).filter(a => a.eventId === event.id)
      const volunteerAttendees = attendees.filter(a => {
        const m = (membersStore.members || []).find(mem => mem.id === a.memberId)
        return m && m.finalTags && m.finalTags.isVolunteer
      })
      return new Set(volunteerAttendees.map(a => a.memberId)).size
    })
    volunteerBaseline.value = Math.round(totals.reduce((s, n) => s + n, 0) / totals.length)
  } else {
    volunteerBaseline.value = 0
  }
}

function createChart() {
  if (!attendanceCanvas.value) return
  const ctx = attendanceCanvas.value.getContext('2d')
  chartInstance = new Chart(ctx, {
    type: 'line',
    data: {
      labels: attendanceLabels.value,
      datasets: [
        // Upper bound (invisible line; used to create shaded area)
        {
          label: 'Upper',
          data: attendanceUpper.value,
          borderColor: 'rgba(99, 102, 241, 0.0)',
          backgroundColor: 'rgba(99, 102, 241, 0.08)',
          fill: '-1', // fill to dataset below (predicted)
          pointRadius: 0,
          tension: 0.2,
          order: 1
        },
        // Predicted line (visible)
        {
          label: 'Forecasted Attendance (ML)',
          data: attendanceForecast.value,
          borderColor: '#6366f1',
          backgroundColor: 'rgba(99, 102, 241, 0.25)',
          borderWidth: 2,
          pointRadius: 3,
          fill: true,
          tension: 0.2,
          order: 2
        },
        // Lower bound (invisible)
        {
          label: 'Lower',
          data: attendanceLower.value,
          borderColor: 'rgba(99, 102, 241, 0.0)',
          backgroundColor: 'rgba(99, 102, 241, 0.08)',
          pointRadius: 0,
          tension: 0.2,
          order: 0
        }
      ]
    },
    options: {
      scales: { y: { beginAtZero: true } },
      plugins: {
        legend: { display: true }
      }
    }
  })
}

function renderChart() {
  nextTick(() => {
    if (!chartInstance) {
      createChart()
      return
    }
    chartInstance.data.labels = attendanceLabels.value
    chartInstance.data.datasets[0].data = attendanceUpper.value
    chartInstance.data.datasets[1].data = attendanceForecast.value
    chartInstance.data.datasets[2].data = attendanceLower.value
    chartInstance.update()
  })
}

onMounted(async () => {
  // ensure stores have fetched data
  // If your stores fetch on login, ensure those calls happen elsewhere (app view)
  await fetchForecast()
  computeBaselines()
  renderChart()
})

// watch stores and recompute
watch(
  () => [eventsStore.events, attendanceStore.allAttendance, membersStore.members],
  async () => {
  await fetchForecast()
  computeBaselines()
  renderChart()
},
{ deep: true }
)

onBeforeUnmount(() => {
  if (chartInstance) {
    chartInstance.destroy()
    chartInstance = null
  }
})
</script>

<style scoped>
/* Forecasts section: tighter and more responsive */
.forecasts-section {
  margin: 1.2rem 0 0.5rem 0;
  padding: 0.5rem 0.5rem 0.5rem 0.5rem;
  background: #fafafa;
  border-radius: 10px;
  box-shadow: 0 2px 8px rgba(20,20,30,0.06);
  width: 100%;
  max-width: 100vw;
  box-sizing: border-box;
}
/* Layout for forecast section */
.forecast-baselines {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  margin-top: 0.5rem;
  align-items: stretch;
  width: 100%;
}
.baseline-card {
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 1px 4px rgba(20,20,30,0.07);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  margin-bottom: 0.5rem;
}
.baseline-card--wide {
  flex: 2 1 420px;
  min-width: 260px;
  max-width: 100%;
  padding: 1rem 1rem 1.2rem 1rem;
  justify-content: flex-start;
  box-sizing: border-box;
}
.forecast-title-row {
  width: 100%;
  margin-bottom: 0.7rem;
}
.forecast-title {
  font-size: 1.1rem;
  font-weight: 700;
  color: #1976D2;
}
.forecast-chart-large {
  width: 100%;
  min-height: 180px;
  height: 28vw;
  max-height: 340px;
  margin-bottom: 0;
  box-sizing: border-box;
}
.baseline-info-row {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  margin-top: 0.2rem;
}
.baseline-label-small {
  font-size: 0.98rem;
  color: #888;
}
.baseline-value-small {
  font-size: 1.5rem;
  font-weight: 700;
  color: #1976D2;
}
.baseline-label-tiny {
  font-size: 0.92rem;
  color: #aaa;
  margin-left: 0.3rem;
}
.baseline-card-group {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  flex: 1 1 140px;
  min-width: 120px;
  max-width: 220px;
  justify-content: flex-start;
}
.baseline-card--narrow {
  padding: 0.7rem 0.7rem 1rem 0.7rem;
  min-width: 120px;
  max-width: 220px;
}
.baseline-value {
  font-size: 2.2rem;
  font-weight: 700;
  color: #1976D2;
  margin: 0.5rem 0 0.2rem 0;
}
.baseline-label {
  font-size: 0.98rem;
  color: #888;
  margin-bottom: 0.5rem;
}
@media (max-width: 900px) {
  .forecast-baselines {
    flex-direction: column;
    gap: 0.7rem;
  }
  .baseline-card--wide, .baseline-card-group, .baseline-card--narrow {
    min-width: 0;
    max-width: 100%;
    padding-left: 0.5rem;
    padding-right: 0.5rem;
  }
  .forecast-chart-large {
    min-height: 100px;
    height: 32vw;
    max-height: 180px;
  }
}
</style>