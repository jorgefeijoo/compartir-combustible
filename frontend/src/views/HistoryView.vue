<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api/index.js'
import PeriodFigures from '../components/PeriodFigures.vue'
import { formatLocalDate } from '../utils/dates.js'
import { formatEuros, formatKm } from '../utils/format.js'

const settlements = ref([])
const loading = ref(true)
const error = ref('')
const openIds = ref(new Set())

onMounted(async () => {
  try {
    settlements.value = (await api.listSettlements()).data // newest first
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

function periodTitle(settlement) {
  const end = formatLocalDate(settlement.period_end)
  return settlement.period_start
    ? `Del ${formatLocalDate(settlement.period_start)} al ${end}`
    : `Desde el inicio hasta el ${end}`
}

function kmByPerson(settlement) {
  return settlement.members.map((member) => `${member.name} ${formatKm(settlement.km_by_user[member.id] ?? 0)}`).join(' · ')
}

function toggle(id) {
  const next = new Set(openIds.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  openIds.value = next
}
</script>

<template>
  <section class="page">
    <div class="page-head">
      <h1>Historial</h1>
      <p class="muted">Periodos ya saldados. No se pueden modificar.</p>
    </div>

    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <p v-else-if="loading" class="muted">Cargando…</p>
    <p v-else-if="!settlements.length" class="muted">Todavía no se han saldado cuentas.</p>

    <div class="list">
      <article v-for="settlement in settlements" :key="settlement.id" class="card settlement" data-test="settlement">
        <h2>{{ periodTitle(settlement) }}</h2>
        <div class="settlement-main">
          <strong>{{ formatEuros(settlement.total_amount) }}</strong>
          <span class="muted">{{ kmByPerson(settlement) }}</span>
        </div>
        <p class="settlement-balance">{{ settlement.balance.text }}</p>
        <p class="muted settlement-meta">Saldado por {{ settlement.closed_by.name }}</p>

        <button
          type="button"
          class="button-small"
          data-action="toggle"
          :aria-expanded="openIds.has(settlement.id) ? 'true' : 'false'"
          :aria-controls="`settlement-${settlement.id}`"
          @click="toggle(settlement.id)"
        >
          {{ openIds.has(settlement.id) ? 'Ocultar detalle' : 'Ver detalle' }}
        </button>
        <div v-if="openIds.has(settlement.id)" :id="`settlement-${settlement.id}`">
          <PeriodFigures :period="settlement" />
        </div>
      </article>
    </div>
  </section>
</template>
