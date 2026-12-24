<script setup>
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { usePendingRequests } from '../composables/usePendingRequests.js'

const pending = usePendingRequests()

const label = computed(() =>
  pending.count.value === 1 ? '1 cambio pendiente de tu aprobación' : `${pending.count.value} cambios pendientes de tu aprobación`,
)

// Plan D8: no push notifications; check when the app is opened or comes back to the front.
function refresh() {
  pending.refresh().catch(() => {})
}

function onVisibility() {
  if (document.visibilityState === 'visible') refresh()
}

onMounted(() => {
  refresh()
  window.addEventListener('focus', refresh)
  document.addEventListener('visibilitychange', onVisibility)
})

onBeforeUnmount(() => {
  window.removeEventListener('focus', refresh)
  document.removeEventListener('visibilitychange', onVisibility)
})
</script>

<template>
  <RouterLink to="/requests" class="pending-link" :class="{ active: pending.count.value > 0 }" :aria-label="label">
    Cambios
    <span v-if="pending.count.value > 0" class="badge-count">{{ pending.count.value }}</span>
  </RouterLink>
</template>
