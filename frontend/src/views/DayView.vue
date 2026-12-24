<script setup>
import { ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { api } from '../api/index.js'
import ShiftCard from '../components/ShiftCard.vue'
import { useAuth } from '../composables/useAuth.js'
import { formatDayTitle, formatRange, touchesDay } from '../utils/dates.js'

const props = defineProps({
  date: { type: String, required: true },
})

const auth = useAuth()
const shifts = ref([])
const pendingCreations = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [shiftsResponse, requestsResponse] = await Promise.all([
      api.listShifts(props.date, props.date),
      api.listRequests({ status: 'pending' }),
    ])
    shifts.value = shiftsResponse.data // already ordered by start (CA-1.2)
    pendingCreations.value = requestsResponse.data.filter(
      (request) => request.action === 'create' && touchesDay(request.proposed_start, request.proposed_end, props.date),
    )
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

watch(() => props.date, load, { immediate: true })
</script>

<template>
  <section class="page">
    <div class="page-head">
      <RouterLink class="back" :to="`/?month=${date.slice(0, 7)}`">‹ Calendario</RouterLink>
      <h1>{{ formatDayTitle(date) }}</h1>
    </div>

    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <p v-else-if="loading" class="muted">Cargando…</p>
    <template v-else>
      <p v-if="!shifts.length && !pendingCreations.length" class="muted">No hay turnos este día.</p>
      <div v-if="shifts.length" class="list">
        <ShiftCard v-for="shift in shifts" :key="shift.id" :shift="shift" />
      </div>

      <section v-if="pendingCreations.length" class="list">
        <h2>Propuestas pendientes</h2>
        <RouterLink
          v-for="request in pendingCreations"
          :key="request.id"
          to="/requests"
          class="shift-card pending"
          :class="`person-${auth.memberIndex(request.target_owner.id)}`"
          data-test="pending-shift"
        >
          <div class="shift-main">
            <span class="shift-time">{{ formatRange(request.proposed_start, request.proposed_end) }}</span>
            <span class="shift-owner">{{ request.target_owner.name }}</span>
          </div>
          <div class="shift-meta">
            <span class="muted">Propuesto por {{ request.requested_by.name }}</span>
            <span class="badge">Pendiente de aprobación</span>
          </div>
        </RouterLink>
      </section>
    </template>

    <RouterLink class="button button-primary" :to="`/shifts/new?date=${date}`">Nuevo turno</RouterLink>
  </section>
</template>
