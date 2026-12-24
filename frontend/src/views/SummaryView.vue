<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api/index.js'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import PeriodFigures from '../components/PeriodFigures.vue'
import { formatLocalDate } from '../utils/dates.js'

const summary = ref(null)
const error = ref('')
const message = ref('')
const confirming = ref(false)
const settling = ref(false)

async function load() {
  try {
    summary.value = (await api.getSummary()).data
  } catch (e) {
    error.value = e.message
  }
}

onMounted(load)

function askConfirmation() {
  error.value = ''
  message.value = ''
  confirming.value = true // CA-10.1
}

async function settle() {
  const { debtor, creditor, amount } = summary.value.balance
  settling.value = true
  try {
    // The balance the user has just confirmed: the backend refuses it if it changed (plan D11).
    await api.settle({ debtor, creditor, amount })
    confirming.value = false
    message.value = 'Cuentas saldadas. Empieza un periodo nuevo.'
    await load()
  } catch (e) {
    confirming.value = false
    if (e.code === 'BALANCE_CHANGED') await load()
    error.value = e.message
  } finally {
    settling.value = false
  }
}
</script>

<template>
  <section class="page">
    <div class="page-head">
      <h1>Resumen</h1>
      <p v-if="summary" class="muted">
        Periodo abierto · {{ summary.period_start ? `Desde el ${formatLocalDate(summary.period_start)}` : 'Desde el inicio' }}
      </p>
    </div>

    <p v-if="message" class="alert alert-success" role="status">{{ message }}</p>
    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <p v-if="!summary && !error" class="muted">Cargando…</p>

    <template v-if="summary">
      <PeriodFigures :period="summary" />
      <button type="button" class="button-primary" data-action="settle" @click="askConfirmation">Saldar cuentas</button>
    </template>

    <ConfirmDialog
      v-if="confirming && summary"
      title="¿Saldar cuentas?"
      confirm-label="Saldar cuentas"
      :busy="settling"
      @confirm="settle"
      @cancel="confirming = false"
    >
      <p>Se cerrará el periodo con este saldo:</p>
      <p class="dialog-balance">{{ summary.balance.text }}</p>
      <p class="muted">Empezará un periodo nuevo con saldo 0 y lo registrado hasta ahora ya no se podrá modificar.</p>
    </ConfirmDialog>
  </section>
</template>
