<script setup>
import { ref, computed } from 'vue'
import { Search, List, LayoutGrid, Filter, ChevronDown, ChevronRight } from 'lucide-vue-next'
import { storeToRefs } from 'pinia'
import { useMembersStore } from '../stores/members'
import { useAttendanceStore } from '../stores/attendance' // 1. Import attendance
import MemberCard from '../components/MemberCard.vue'
import MemberDetailsModal from '../components/MemberDetailsModal.vue'
import Modal from '../components/Modal.vue'

// --- Store Setup ---
const membersStore = useMembersStore()
const { members, leaders } = storeToRefs(membersStore)
const attendanceStore = useAttendanceStore() // 2. Get attendance store
const { currentEventAttendees } = storeToRefs(attendanceStore) // 3. Get the list of who is present

// --- Page State ---
const viewMode = ref('list')
const showMemberModal = ref(false)
const selectedMember = ref(null)
const expandedDgroups = ref([])
const searchQuery = ref('')
const filterTag = ref('all')

// --- NEW ATTENDANCE SET ---
// 4. This is a super-fast way to check if a member is present
const presentMemberIds = computed(() => {
  return new Set(currentEventAttendees.value.map(att => att.memberId))
})

// --- Functions ---
function openMemberDetails(member) {
  selectedMember.value = member
  showMemberModal.value = true
}

function handleSaveChanges(updatedMember) {
  membersStore.updateMember(updatedMember)
  showMemberModal.value = false
}

function handleDeleteMember(memberId) {
  membersStore.deleteMember(memberId)
  showMemberModal.value = false 
}

// --- Dgroup Functions ---
function toggleDgroup(leaderName) {
  const index = expandedDgroups.value.indexOf(leaderName)
  if (index > -1) {
    expandedDgroups.value.splice(index, 1) // Collapse
  } else {
    expandedDgroups.value.push(leaderName) // Expand
  }
}

// 5. THIS FUNCTION IS NOW FIXED
// It uses the new 'presentMemberIds' set
function getDgroupAttendance(leaderMembers) {
  let presentCount = 0
  for (const member of leaderMembers) {
    if (presentMemberIds.value.has(member.id)) {
      presentCount++
    }
  }
  const totalCount = leaderMembers.length
  return `${presentCount}/${totalCount} Present`
}

// --- Computed Properties ---
const filteredMembers = computed(() => {
  let list = members.value

  if (searchQuery.value.trim() !== '') {
    const query = searchQuery.value.toLowerCase()
    list = list.filter(member => 
      member.firstName.toLowerCase().includes(query) ||
      member.lastName.toLowerCase().includes(query) ||
      member.email.toLowerCase().includes(query)
    )
  }

  // 6. THIS FILTER IS NOW FIXED
  const tag = filterTag.value
  if (tag === 'all') { /* no filter */ } 
  else if (tag === 'present') {
    list = list.filter(m => presentMemberIds.value.has(m.id))
  } 
  else if (tag === 'absent') {
    list = list.filter(m => !presentMemberIds.value.has(m.id))
  }
  else if (tag === 'elevate') { list = list.filter(m => m.finalTags.ageCategory === 'Elevate') } 
  else if (tag === 'b1g') { list = list.filter(m => m.finalTags.ageCategory === 'B1G') } 
  else if (tag === 'first-timers') { list = list.filter(m => m.finalTags.isFirstTimer) } 
  else if (tag === 'seekers') { list = list.filter(m => m.finalTags.isSeeker) }
  
  return list
})

const membersByDgroup = computed(() => {
  const groups = {}
  leaders.value.forEach(leader => {
    groups[`${leader.firstName} ${leader.lastName}`] = []
  })
  groups['Unassigned'] = []

  members.value.forEach(member => {
    const leaderName = member.dgroupLeader
    
    if (leaderName && groups.hasOwnProperty(leaderName)) {
      groups[leaderName].push(member)
    } else if (!leaderName) {
      if (!member.finalTags.isDgroupLeader || member.dgroupLeader) {
         groups['Unassigned'].push(member)
      }
    }
  })
  
  if(groups['Unassigned'].length === 0) {
    delete groups['Unassigned']
  }
  
  return groups
})
</script>

<template>
  <div class="members-container">
    <div class="members-header">
      <h1>Members Directory</h1>
    </div>

    <!-- Controls are all the same -->
    <div class="controls-wrapper">
      <div class="search-bar">
        <Search :size="20" class="search-icon" />
        <input 
          type="text" 
          placeholder="Search by name or email..."
          v-model="searchQuery"
        >
      </div>
      <div class="view-toggle">
        <button 
          :class="{ active: viewMode === 'list' }" 
          @click="viewMode = 'list'"
        >
          <List :size="16" /> List
        </button>
        <button 
          :class="{ active: viewMode === 'dgroup' }"
          @click="viewMode = 'dgroup'"
        >
          <LayoutGrid :size="16" /> Dgroup
        </button>
      </div>
    </div>
    
    <!-- Filters are all the same -->
    <div class="filter-wrapper" v-if="viewMode === 'list'">
      <Filter :size="16" class="filter-icon" />
      <label for="filter-select">Filter by:</label>
      <select id="filter-select" v-model="filterTag">
        <option value="all">All Members</option>
        <option value="present">Present Today</option>
        <option value="absent">Absent Today</option>
        <option value="elevate">Elevate (12-21)</option>
        <option value="b1g">B1G (22+)</option>
        <option value="first-timers">First Timers</option>
        <option value="seekers">Seekers</option>
      </select>
    </div>
    
    <!-- 7. THIS IS THE FIX FOR THE LIST VIEW -->
    <div class="member-list" v-if="viewMode === 'list'">
      <MemberCard 
        v-for="member in filteredMembers" 
        :key="member.id"
        :member="member"
        :isPresent="presentMemberIds.has(member.id)"
        @click="openMemberDetails(member)"
      />
      <div v-if="filteredMembers.length === 0" class="no-results">
        <p>No members match your criteria.</p>
      </div>
    </div>

    <!-- 8. THIS IS THE FIX FOR THE DGROUP VIEW -->
    <div class="dgroup-view" v-if="viewMode === 'dgroup'">
      <div v-if="Object.keys(membersByDgroup).length === 0" class="no-results">
        <p>No members found to group.</p>
      </div>
      
      <div 
        v-for="(leaderMembers, leaderName) in membersByDgroup" 
        :key="leaderName" 
        class="dgroup-card"
      >
        <div class="dgroup-header" @click="toggleDgroup(leaderName)">
          <div class="header-info">
            <h3 class="dgroup-leader-name">{{ leaderName }}</h3>
            <span class="dgroup-stats">
              {{ leaderMembers.length }} Members | {{ getDgroupAttendance(leaderMembers) }}
            </span>
          </div>
          <ChevronDown v-if="expandedDgroups.includes(leaderName)" :size="20" />
          <ChevronRight v-else :size="20" />
        </div>
        
        <div v-if="expandedDgroups.includes(leaderName)" class="dgroup-member-list">
          <MemberCard 
            v-for="member in leaderMembers" 
            :key="member.id"
            :member="member"
            :isPresent="presentMemberIds.has(member.id)"
            @click="openMemberDetails(member)"
          />
          <p v-if="leaderMembers.length === 0" class="no-members-text">
            This leader has no members assigned yet.
          </p>
        </div>
      </div>
    </div>

  </div>
  
  <!-- The modal is unchanged -->
  <Modal v-if="showMemberModal" @close="showMemberModal = false">
    <MemberDetailsModal 
      v-if="selectedMember"
      :member="selectedMember" 
      @close="showMemberModal = false"
      @saveChanges="handleSaveChanges"
      @deleteMember="handleDeleteMember"
    />
  </Modal>

</template>

<style scoped>
.members-container {
  padding: 20px;
}
.members-header {
  margin-bottom: 20px;
}
.members-header h1 {
  font-size: 28px;
  font-weight: 700;
  margin: 0;
}
.controls-wrapper {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  gap: 16px;
}
.search-bar {
  flex-grow: 1;
  position: relative;
}
.search-icon {
  position: absolute;
  left: 14px;
  top: 50%;
  transform: translateY(-50%);
  color: #90A4AE;
}
.search-bar input {
  width: 100%;
  padding: 12px 12px 12px 44px;
  border-radius: 8px;
  border: 1px solid #B0BEC5;
  font-size: 16px;
  box-sizing: border-box;
}
.view-toggle {
  display: flex;
  background-color: #CFD8DC;
  border-radius: 8px;
  padding: 4px;
}
.view-toggle button {
  background: none;
  border: none;
  padding: 6px 12px;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 500;
  color: #546E7A;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
}
.view-toggle button.active {
  background-color: #fff;
  color: #1976D2;
  box-shadow: 0 1px 3px rgba(0,0,0,0.1);
}
.filter-wrapper {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 24px;
}
.filter-icon { color: #546E7A; }
.filter-wrapper label {
  font-size: 14px;
  font-weight: 500;
  color: #37474F;
}
.filter-wrapper select {
  padding: 8px 12px;
  font-size: 14px;
  border-radius: 6px;
  border: 1px solid #B0BEC5;
}
.member-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.no-results {
  padding: 40px;
  text-align: center;
  background-color: #fff;
  border-radius: 12px;
  color: #78909C;
}
.no-results p {
  margin: 0;
  font-size: 16px;
}
.dgroup-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.dgroup-card {
  background-color: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}
.dgroup-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  cursor: pointer;
}
.dgroup-header:hover {
  background-color: #f9f9f9;
}
.dgroup-leader-name {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #0D47A1;
}
.dgroup-stats {
  font-size: 14px;
  color: #546E7A;
  margin-top: 4px;
}
.dgroup-member-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 0 16px 16px 16px;
  border-top: 1px solid #ECEFF1;
}
.no-members-text {
  font-size: 14px;
  color: #78909C;
  text-align: center;
}
</style>