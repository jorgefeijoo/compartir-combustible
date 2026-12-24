<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { api } from '../api/index.js'
import { useAuth } from '../composables/useAuth.js'
import { addMonths, formatMonth, monthBounds, monthGrid, monthKey, parseMonthKey, todayKey, touchesDay } from '../utils/dates.js'

const WEEKDAYS = ['L', 'M', 'X', 'J', 'V', 'S', 'D']

const route = useRoute()
const auth = useAuth()

const month = computed(() => parseMonthKey(route.query.month))
const currentKey = computed(() => monthKey(month.value))
const weeks = computed(() => monthGrid(month.value.year, month.value.month))
const today = todayKey()

const shifts = ref([])
const pendingCreations = ref([])
const error = ref('')

async function load() {
  error.value = ''
  const { first, last } = monthBounds(month.value)
  try {
    const [shiftsResponse, requestsResponse] = await Promise.all([
      api.listShifts(first, last),
      api.listRequests({ status: 'pending' }),
    ])
    shifts.value = shiftsResponse.data
    pendingCreations.value = requestsResponse.data.filter((request) => request.action === 'create')
  } catch (e) {
    error.value = e.message
  }
}

watch(currentKey, load, { immediate: true })

/** One dot per shift touching the day: color of its owner, hollow when pending (CA-1.1). */
function dotsFor(key) {
  const confirmed = shifts.value
    .filter((shift) => touchesDay(shift.start, shift.end, key))
    .map((shift) => ({ id: `s${shift.id}`, cls: `person-${auth.memberIndex(shift.owner.id)}` }))
  const pending = pendingCreations.value
    .filter((request) => touchesDay(request.proposed_start, request.proposed_end, key))
    .map((request) => ({ id: `r${request.id}`, cls: `person-${auth.memberIndex(request.target_owner.id)} pending` }))
  return [...confirmed, ...pending]
}
</script>

<template>
  <section class="page">
    <div class="month-head">
      <RouterLink class="button month-nav" data-test="prev-month" :to="`/?month=${monthKey(addMonths(month, -1))}`" aria-label="Mes anterior">‹</RouterLink>
      <h1>{{ formatMonth(month) }}</h1>
      <RouterLink class="button month-nav" data-test="next-month" :to="`/?month=${monthKey(addMonths(month, 1))}`" aria-label="Mes siguiente">›</RouterLink>
    </div>

    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>

    <div class="calendar card">
      <span v-for="weekday in WEEKDAYS" :key="weekday" class="weekday">{{ weekday }}</span>
      <RouterLink
        v-for="day in weeks.flat()"
        :key="day.key"
        :to="`/day/${day.key}`"
        :data-day="day.key"
        class="day"
        :class="{ 'out-of-month': !day.inMonth, today: day.key === today }"
      >
        <span class="day-number">{{ day.day }}</span>
        <span class="dots">
          <span v-for="dot in dotsFor(day.key)" :key="dot.id" class="dot" :class="dot.cls" />
        </span>
      </RouterLink>
    </div>

    <ul class="legend">
      <li v-for="(member, index) in auth.members.value" :key="member.id">
        <span class="dot" :class="`person-${index}`" /> {{ member.name }}
      </li>
      <li><span class="dot pending person-0" /> Pendiente de aprobación</li>
    </ul>

    <RouterLink class="button button-primary" to="/shifts/new">Nuevo turno</RouterLink>
  </section>
</template>
