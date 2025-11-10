<template>
  <div class="forecast-section">
    <h2>Forecasting</h2>
    <div class="forecast-item">
      <h3>Baseline Attendance</h3>
      <p>Expected turnout: <b>{{ attendanceBaseline }}</b> members</p>
      <canvas ref="attendanceCanvas"></canvas>
    </div>
    <div class="forecast-item">
      <h3>Active D-Groups</h3>
      <p>Current active groups: <b>{{ dgroupBaseline }}</b></p>
    </div>
    <div class="forecast-item">
      <h3>Volunteer Count</h3>
      <p>Average volunteers needed/available: <b>{{ volunteerBaseline }}</b></p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, nextTick, onBeforeUnmount } from 'vue'
import Chart from 'chart.js/auto'
import { useEventsStore } from '@/stores/events'
import { useAttendanceStore } from '@/stores/attendance'
import { useMembersStore } from '@/stores/members'
import { useLeadersStore } from '@/stores/leaders'

// Use environment variable (Vite) for ML API base URL
const ML_API_BASE = import.meta.env.VITE_ML_API_URL || 'http://localhost:8000'

const eventsStore = useEventsStore()
const attendanceStore = useAttendanceStore()
const membersStore = useMembersStore()
const leadersStore = useLeadersStore()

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
  dgroupBaseline.value = (leadersStore.leaders || []).length || 0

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
  () => [eventsStore.events, attendanceStore.allAttendance, membersStore.members, leadersStore.leaders],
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
.forecast-section {
  margin: 2rem 0;
  padding: 1rem;
  background: #fafafa;
  border-radius: 10px;
  box-shadow: 0 2px 8px rgba(20,20,30,0.06);
}
.forecast-item {
  margin-bottom: 2rem;
}
</style>