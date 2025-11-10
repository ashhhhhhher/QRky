<style scoped>

.insights-container {
  padding: 20px;
  max-width: 100%;
}
.insights-header {
  margin-bottom: 20px;
  text-align: left;
}
.insights-header h1 {
  font-size: 28px;
  font-weight: 700;
  color: #1976D2;
  margin-bottom: 0.3rem;
}
.insights-header p {
  color: #666;
  font-size: 1.05rem;
}

/* KPI Grid */

.kpi-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin: 32px 0 32px 0;
}
.kpi-card {
  flex: 1 1 220px;
  min-width: 220px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 1px 6px rgba(20,20,30,0.07);
  padding: 24px 18px 24px 18px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  position: relative;
}
.kpi-card.is-clickable {
  cursor: pointer;
  transition: box-shadow 0.2s;
}
.kpi-card.is-clickable:hover {
  box-shadow: 0 4px 16px rgba(25, 118, 210, 0.13);
}
.kpi-value {
  font-size: 2.1rem;
  font-weight: 700;
  color: #1976D2;
  margin: 0.5rem 0 0.2rem 0;
}
.kpi-detail-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.5rem 1.2rem;
  margin-top: 0.7rem;
}
.kpi-detail-grid div {
  text-align: left;
}
.kpi-detail {
  color: #888;
  font-size: 1.02rem;
  margin-bottom: 0.3rem;
}
.kpi-sub-grid {
  display: flex;
  gap: 1.2rem;
  margin-top: 0.5rem;
}
.kpi-sub-label {
  color: #888;
  font-size: 0.98rem;
}
.kpi-sub-value {
  font-weight: 600;
  color: #1976D2;
  margin-left: 0.2rem;
}
.kpi-value-alt {
  font-size: 1.2rem;
  font-weight: 600;
  color: #42A5F5;
  margin-top: 0.2rem;
}
.click-hint {
  font-size: 12px;
  color: #1976D2;
  font-weight: 500;
  margin-top: 4px;
  display: block;
}

/* Charts Grid */

.charts-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 32px;
}
.chart-card {
  flex: 1 1 350px;
  min-width: 320px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 1px 6px rgba(20,20,30,0.07);
  padding: 24px 18px 24px 18px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}
.chart-card h3 {
  font-size: 1.1rem;
  font-weight: 700;
  color: #1976D2;
  margin-bottom: 0.7rem;
}
.chart-wrapper {
  width: 100%;
  min-height: 200px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.chart-card-full {
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 1px 6px rgba(20,20,30,0.07);
  padding: 24px 18px 24px 18px;
  margin-bottom: 32px;
}
.chart-card-full h3 {
  font-size: 1.1rem;
  font-weight: 700;
  color: #1976D2;
  margin-bottom: 0.7rem;
}

/* Inactive Members List */

.list-card {
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 1px 6px rgba(20,20,30,0.07);
  padding: 24px 18px 24px 18px;
  margin-bottom: 32px;
}
.list-card h3 {
  font-size: 1.1rem;
  font-weight: 700;
  color: #1976D2;
  margin-bottom: 0.5rem;
}
.list-subtitle {
  color: #888;
  font-size: 1.01rem;
  margin-bottom: 0.7rem;
}
.member-follow-list {
  list-style: none;
  padding: 0;
  margin: 0;
}
.member-follow-list li {
  padding: 0.5rem 0;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
}
.member-follow-list li:last-child {
  border-bottom: none;
}
.member-follow-list strong {
  color: #1976D2;
  font-weight: 600;
}
.member-follow-list span {
  color: #666;
  font-size: 0.98rem;
}
.no-data-text {
  color: #aaa;
  font-size: 1.01rem;
  margin-top: 1.2rem;
  text-align: center;
}

@media (max-width: 900px) {
  .kpi-grid, .charts-grid {
    flex-direction: column;
    gap: 12px;
  }
  .chart-card, .kpi-card {
    min-width: 0;
    padding: 16px 8px 16px 8px;
  }
  .list-card, .chart-card-full {
    padding: 16px 8px 16px 8px;
  }
}
</style>
<script setup>
import { computed, ref, onMounted, nextTick, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useMembersStore } from '../stores/members'
import { useEventsStore } from '../stores/events'
import { useAttendanceStore } from '../stores/attendance'
import BarChart from '../components/charts/BarChart.vue'
import DoughnutChart from '../components/charts/DoughnutChart.vue'
import Modal from '../components/Modal.vue'
import DgroupMatchingModal from '../components/DgroupMatchingModal.vue'
import Forecasts from '../components/Forecasts.vue'

// --- Store Setup ---
const membersStore = useMembersStore()
const { members, leaders, seekers } = storeToRefs(membersStore)
const { allEvents } = storeToRefs(useEventsStore())
const { allAttendance } = storeToRefs(useAttendanceStore())

// --- Modal State ---
const showDgroupModal = ref(false)

// --- Chart Options ---
const historicalChartOptions = ref({
  responsive: true,
  maintainAspectRatio: false,
  plugins: { 
    legend: { display: false },
    datalabels: { display: false }
  },
  scales: {
    y: {
      beginAtZero: true,
      ticks: { stepSize: 1 }
    }
  }
})

const doughnutChartOptions = ref({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { position: 'bottom' },
    datalabels: {
      formatter: value => value > 0 ? value : '',
      color: '#333',
      font: { weight: 'bold', size: 14 }
    }
  }
})

const genderAgeChartOptions = ref({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: true },
    datalabels: {
      formatter: value => value > 0 ? value : '',
      color: '#fff',
      anchor: 'center',
      align: 'center',
      font: { weight: 'bold' }
    }
  },
  scales: {
    x: { stacked: false },
    y: { beginAtZero: true, stacked: false, ticks: { stepSize: 1 } }
  }
})

// --- KPI Data Computations ---
const demographics = computed(() => ({
  total: members.value.length,
  regulars: members.value.filter(m => m.finalTags.isRegular).length,
  leaders: members.value.filter(m => m.finalTags.isDgroupLeader).length,
  firstTimers: members.value.filter(m => m.finalTags.isFirstTimer).length,
  volunteers: members.value.filter(m => m.finalTags.isVolunteer).length,
}))

const attendanceTrends = computed(() => {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const pastEvents = allEvents.value.filter(
    e => new Date(e.date + 'T00:00:00') <= today
  );
  if (pastEvents.length === 0) return { avg: 0, high: 0, low: 0 };
  const attendanceCounts = pastEvents.map(event =>
    allAttendance.value.filter(att => att.eventId === event.id).length
  );
  const totalAttendance = attendanceCounts.reduce((sum, count) => sum + count, 0);
  const avg = (totalAttendance / pastEvents.length).toFixed(1);
  return { avg, high: Math.max(...attendanceCounts), low: Math.min(...attendanceCounts) };
})

const conversionRate = computed(() => {
  const firstTimers = members.value.filter(m => m.finalTags.isFirstTimer);
  const totalFirstTimers = firstTimers.length;
  let convertedCount = 0;
  firstTimers.forEach(ft => {
    const isConverted = ft.finalTags.isRegular || !!ft.dgroupLeader
    const attendanceCount = allAttendance.value.filter(att => att.memberId === ft.id).length
    if (isConverted && attendanceCount >= 2) {
      convertedCount++
    }
  })
  const total = totalFirstTimers + convertedCount;
  if (total === 0) return { rate: 0, converted: 0, total: 0 };
  const rate = Math.round((convertedCount / total) * 100);
  return { rate, converted: convertedCount, total };
})

const dgroupMatching = computed(() => {
  const totalCapacity = leaders.value.reduce((sum, leader) => sum + (leader.dgroupCapacity || 8), 0)
  const totalMembersInDgroups = members.value.filter(m => !!m.dgroupLeader).length
  const openSlots = totalCapacity - totalMembersInDgroups
  return {
    seekers: seekers.value.length,
    openSlots: openSlots > 0 ? openSlots : 0
  }
})

const categoryDistributionData = computed(() => {
  const d = demographics.value;
  return {
    labels: ['Regulars', 'Dgroup Leaders', 'First Timers', 'Volunteers'],
    datasets: [{
      backgroundColor: ['#1976D2', '#42A5F5', '#FFCA28', '#90A4AE'],
      data: [d.regulars, d.leaders, d.firstTimers, d.volunteers]
    }]
  }
})

const genderAgeDistributionData = computed(() => {
  const malesElevate = members.value.filter(m => m.gender === 'Male' && m.finalTags.ageCategory === 'Elevate').length;
  const malesB1G = members.value.filter(m => m.gender === 'Male' && m.finalTags.ageCategory === 'B1G').length;
  const femalesElevate = members.value.filter(m => m.gender === 'Female' && m.finalTags.ageCategory === 'Elevate').length;
  const femalesB1G = members.value.filter(m => m.gender === 'Female' && m.finalTags.ageCategory === 'B1G').length;
  return {
    labels: ['Elevate (12-21)', 'B1G (22+)'],
    datasets: [
      {
        label: 'Male',
        backgroundColor: '#0D47A1',
        data: [malesElevate, malesB1G]
      },
      {
        label: 'Female',
        backgroundColor: '#42A5F5',
        data: [femalesElevate, femalesB1G]
      }
    ]
  }
})

const historicalAttendanceData = computed(() => {
  const recentEvents = allEvents.value.slice(0, 10).reverse()
  const labels = recentEvents.map(event => event.name)
  const data = recentEvents.map(event =>
    allAttendance.value.filter(att => att.eventId === event.id).length
  )
  return {
    labels,
    datasets: [{
      label: 'Total Attendance',
      backgroundColor: '#1E88E5',
      data
    }]
  }
})

const inactiveMembers = computed(() => {
  const recentEventIds = allEvents.value.slice(0, 3).map(e => e.id)
  if (recentEventIds.length === 0) return []
  const activeMemberIds = new Set(
    allAttendance.value
      .filter(att => recentEventIds.includes(att.eventId))
      .map(att => att.memberId)
  )
  return members.value.filter(member =>
    !activeMemberIds.has(member.id) && !member.finalTags.isFirstTimer
  )
})

</script>

<template>
  <div class="insights-container">
    <div class="insights-header">
      <h1>Analytics Insights</h1>
      <p>Analyze historical trends and member engagement.</p>
    </div>

    <!-- --- Forecasts Section (Refactored) --- -->
    <Forecasts />

    <!-- 1. Key Metrics Row (NEW STYLES) -->
    <div class="kpi-grid">
      <div class="kpi-card">
        <h4>Total Members</h4>
        <div class="kpi-value">{{ demographics.total }}</div>
        <div class="kpi-detail-grid">
          <div>
            <strong>{{ demographics.regulars }}</strong>
            <span>Regulars</span>
          </div>
          <div>
            <strong>{{ demographics.leaders }}</strong>
            <span>Leaders</span>
          </div>
          <div>
            <strong>{{ demographics.firstTimers }}</strong>
            <span>First Timers</span>
          </div>
          <div>
            <strong>{{ demographics.volunteers }}</strong>
            <span>Volunteers</span>
          </div>
        </div>
      </div>
      
      <div class="kpi-card">
        <h4>Attendance Trends</h4>
        <div class="kpi-value">{{ attendanceTrends.avg }}</div>
        <div class="kpi-detail">Average Attendance</div>
        <div class="kpi-sub-grid">
          <div>
            <span class="kpi-sub-label">High</span>
            <span class="kpi-sub-value">{{ attendanceTrends.high }}</span>
          </div>
          <div>
            <span class="kpi-sub-label">Low</span>
            <span class="kpi-sub-value">{{ attendanceTrends.low }}</span>
          </div>
        </div>
      </div>
      
      <div class="kpi-card">
        <h4>First Timer Conversion</h4>
        <div class="kpi-value">{{ conversionRate.rate }}%</div>
        <div class="kpi-detail">
          ({{ conversionRate.converted }} of {{ conversionRate.total }} total)
        </div>
      </div>
      
      <div class="kpi-card is-clickable" @click="showDgroupModal = true">
        <h4>Dgroup Matching</h4>
        <div class="kpi-value">{{ dgroupMatching.seekers }}</div>
        <div class="kpi-detail">Seekers needing a group</div>
        <div class="kpi-value-alt">{{ dgroupMatching.openSlots }}</div>
        <div class="kpi-detail">Open Dgroup slots</div>
        <span class="click-hint">Click to view details</span>
      </div>
    </div>

    <!-- 2. Charts Grid (UPDATED) -->
    <div class="charts-grid">
      <div class="chart-card">
        <h3>Member Category Distribution</h3>
        <div class="chart-wrapper" style="height: 350px;">
          <DoughnutChart 
            v-if="demographics.total > 0"
            :chartData="categoryDistributionData" 
            :chartOptions="doughnutChartOptions"
          />
          <p v-else class="no-data-text">No members registered yet.</p>
        </div>
      </div>
      
      <div class="chart-card">
        <h3>Gender & Age Distribution</h3>
        <div class="chart-wrapper" style="height: 350px;">
          <BarChart 
            v-if="members.length > 0"
            :chartData="genderAgeDistributionData" 
            :chartOptions="genderAgeChartOptions" 
          />
          <p v-else class="no-data-text">No members registered yet.</p>
        </div>
      </div>
    </div>

    <!-- 3. Historical Attendance Chart -->
    <div class="chart-card-full">
      <h3>Historical Attendance (Last 10 Events)</h3>
      <div class="chart-wrapper" style="height: 350px;">
        <BarChart 
          v-if="historicalAttendanceData.labels.length > 0"
          :chartData="historicalAttendanceData" 
          :chartOptions="historicalChartOptions" 
        />
        <p v-else class="no-data-text">No event data yet. Create an event and record attendance to see a trend.</p>
      </div>
    </div>
    
    <!-- 4. Inactive Member List -->
    <div class="list-card">
      <h3>Inactive Members (For Follow-up)</h3>
      <p class="list-subtitle">Members who have not attended the last 3 events.</p>
      <ul v-if="inactiveMembers.length > 0" class="member-follow-list">
        <li v-for="member in inactiveMembers" :key="member.id">
          <strong>{{ member.firstName }} {{ member.lastName }}</strong>
          <span>{{ member.email || 'No Email' }}</span>
        </li>
      </ul>
      <p v-else class="no-data-text">No inactive members found. Great job!</p>
    </div>
  </div>
  
  <Modal v-if="showDgroupModal" @close="showDgroupModal = false" size="xl">
    <DgroupMatchingModal @close="showDgroupModal = false" />
  </Modal>
  
</template>