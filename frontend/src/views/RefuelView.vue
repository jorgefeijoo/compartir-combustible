<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api/index.js'
import RefuelForm from '../components/RefuelForm.vue'
import { useAuth } from '../composables/useAuth.js'
import { formatDate, formatEuros, formatLiters } from '../utils/format.js'

const auth = useAuth()

const refuels = ref([])
const loading = ref(true)
const error = ref('')
const message = ref('')
const adding = ref(false)
const editingId = ref(null)
const confirmingId = ref(null)

async function load() {
  error.value = ''
  try {
    refuels.value = (await api.listRefuels()).data
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

onMounted(load)

async function onSaved() {
  adding.value = false
  editingId.value = null
  message.value = 'Repostaje guardado.'
  await load()
}

async function remove(refuel) {
  error.value = ''
  try {
    await api.deleteRefuel(refuel.id)
    confirmingId.value = null
    message.value = 'Repostaje eliminado.'
    await load()
  } catch (e) {
    error.value = e.message
  }
}
</script>

<template>
  <section class="page">
    <div class="page-head">
      <h1>Repostajes</h1>
      <p class="muted">Del periodo actual, desde la última vez que se saldaron las cuentas.</p>
    </div>

    <p v-if="message" class="alert alert-success" role="status">{{ message }}</p>
    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>

    <button v-if="!adding" type="button" class="button-primary" @click="adding = true; message = ''">Añadir repostaje</button>
    <div v-else class="card">
      <RefuelForm @saved="onSaved" @cancel="adding = false" />
    </div>

    <p v-if="loading" class="muted">Cargando…</p>
    <p v-else-if="!refuels.length" class="muted">Todavía no hay repostajes en este periodo.</p>

    <div class="list">
      <article
        v-for="refuel in refuels"
        :key="refuel.id"
        class="card refuel"
        :class="`person-${auth.memberIndex(refuel.paid_by.id)}`"
        data-test="refuel"
      >
        <RefuelForm v-if="editingId === refuel.id" :refuel="refuel" @saved="onSaved" @cancel="editingId = null" />
        <template v-else>
          <div class="refuel-main">
            <strong>{{ formatEuros(refuel.amount) }}</strong>
            <span>{{ formatLiters(refuel.liters) }}</span>
          </div>
          <div class="refuel-meta">
            <span>{{ formatDate(refuel.date) }}</span>
            <span class="payer">Pagó {{ refuel.paid_by.name }}</span>
            <a v-if="refuel.ticket_photo_url" :href="refuel.ticket_photo_url" target="_blank" rel="noopener">Ver ticket</a>
          </div>
          <div v-if="confirmingId === refuel.id" class="actions">
            <button type="button" @click="confirmingId = null">Cancelar</button>
            <button type="button" class="button-danger" data-action="confirm-delete" @click="remove(refuel)">Sí, eliminar</button>
          </div>
          <div v-else class="actions">
            <button type="button" @click="editingId = refuel.id; message = ''">Editar</button>
            <button type="button" class="button-danger" data-action="delete" @click="confirmingId = refuel.id">Eliminar</button>
          </div>
        </template>
      </article>
    </div>
  </section>
</template>
