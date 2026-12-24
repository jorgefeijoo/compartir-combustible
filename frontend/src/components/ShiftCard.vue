<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuth } from '../composables/useAuth.js'
import { formatRange } from '../utils/dates.js'

const props = defineProps({
  shift: { type: Object, required: true },
})

const auth = useAuth()

const STATUS_LABELS = { scheduled: 'Programado', in_progress: 'En curso', completed: 'Completado' }

const statusText = computed(() => {
  const { status, distance_km: distance } = props.shift
  return status === 'completed' && distance != null ? `Completado · ${distance} km` : STATUS_LABELS[status]
})
</script>

<template>
  <RouterLink
    :to="`/shifts/${shift.id}`"
    class="shift-card"
    :class="`person-${auth.memberIndex(shift.owner.id)}`"
    data-test="shift"
  >
    <div class="shift-main">
      <span class="shift-time">{{ formatRange(shift.start, shift.end) }}</span>
      <span class="shift-owner">{{ shift.owner.name }}</span>
    </div>
    <div class="shift-meta">
      <span class="muted">{{ statusText }}</span>
      <span v-if="shift.pending_request_id" class="badge">Cambio pendiente de aprobación</span>
      <span v-else class="chip">Confirmado</span>
    </div>
  </RouterLink>
</template>
