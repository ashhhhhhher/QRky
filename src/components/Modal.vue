<script setup>
import { computed } from 'vue'

// 1. Define props
const props = defineProps({
  size: String // 'default' or 'xl'
})

const emit = defineEmits(['close'])

// 2. Compute the class based on the prop
const modalSizeClass = computed(() => {
  if (props.size === 'xl') {
    return 'modal-xl'
  }
  return 'modal-default'
})
</script>

<template>
  <div class="modal-overlay" @click.self="emit('close')">
    
    <!-- 3. Apply the dynamic class -->
    <div class="modal-content" :class="modalSizeClass">
      
      <button class="close-btn" @click="emit('close')">
        &times;
      </button>

      <slot></slot>

    </div>
  </div>
</template>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 20px;
}

.modal-content {
  background-color: white;
  border-radius: 12px;
  padding: 24px;
  position: relative;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
  max-height: 90vh; /* Add max-height for very tall content */
  display: flex; /* Helps with internal layout */
  flex-direction: column;
}

/* 4. Define the size classes */
.modal-content.modal-default {
  width: 90%;
  max-width: 500px;
}
.modal-content.modal-xl {
  width: 95%;
  max-width: 900px; /* Much wider for tables */
}

.close-btn {
  position: absolute;
  top: 10px;
  right: 10px;
  background: none;
  border: none;
  font-size: 28px;
  color: #999;
  cursor: pointer;
  line-height: 1;
}
</style>