<script setup>
import { computed, watch } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import NavBar from './components/NavBar.vue'
import { useAuthStore } from './stores/auth'
import { useMembersStore } from './stores/members'
import { useEventsStore } from './stores/events'
import { useAttendanceStore } from './stores/attendance'

const authStore = useAuthStore()
const membersStore = useMembersStore()
const eventsStore = useEventsStore()
const attendanceStore = useAttendanceStore()

const route = useRoute()

const isAuthReady = computed(() => authStore.isAuthReady)
const showNav = computed(() => route.name !== 'login')

// Watch for the user to log in
watch(() => authStore.user, (newUser, oldUser) => {
  if (newUser && !oldUser) {
    // User has just logged in
    console.log("User logged in! Fetching data...")
    membersStore.fetchMembers()
    eventsStore.fetchEvents()
    attendanceStore.fetchAllAttendance() // <-- make sure this exists in your attendance store
  }
}, { immediate: true })

// Watch for the currentEvent to be loaded
watch(() => eventsStore.currentEvent, (newEvent, oldEvent) => {
  if (newEvent) {
    // As soon as we know the current event, fetch its attendance
    console.log("Current event set. Fetching attendance for:", newEvent.id)
    attendanceStore.fetchAttendanceForEvent(newEvent.id)
  }
}, { immediate: true })
</script>

<template>
  <div v-if="!isAuthReady" class="loading-container">
    <div class="spinner"></div>
    <p>Loading Your Dashboard...</p>
  </div>

  <div v-else class="app-wrapper">
    <main class="main-content">
      <RouterView />
    </main>
    <NavBar v-if="showNav" />
  </div>
</template>

<style>
/* your css here */
</style>