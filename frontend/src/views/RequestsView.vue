<script setup>
import { onMounted, ref } from 'vue'
import { useAuth } from '../composables/useAuth.js'
import { usePendingRequests } from '../composables/usePendingRequests.js'
import { describeRequest, describeResult } from '../utils/requests.js'

const auth = useAuth()
const pending = usePendingRequests()

const loading = ref(true)
const busyId = ref(null)
const error = ref('')
const message = ref('')

onMounted(async () => {
  try {
    await pending.refresh()
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

async function act(action, request) {
  error.value = ''
  message.value = ''
  busyId.value = request.id
  try {
    message.value = describeResult(await pending[action](request.id))
  } catch (e) {
    error.value = e.message
  } finally {
    busyId.value = null
  }
}
</script>

<template>
  <section class="page">
    <h1>Cambios pendientes</h1>

    <p v-if="message" class="alert alert-success" role="status">{{ message }}</p>
    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <p v-if="loading" class="muted">Cargando…</p>

    <template v-else>
      <section class="list">
        <h2>Para aprobar</h2>
        <p v-if="!pending.state.forMe.length" class="muted">No tienes cambios pendientes de aprobar.</p>
        <article
          v-for="request in pending.state.forMe"
          :key="request.id"
          class="card request"
          :class="`person-${auth.memberIndex(request.requested_by.id)}`"
          data-test="request-for-me"
        >
          <p>{{ describeRequest(request, auth.user.value?.id) }}</p>
          <div class="actions">
            <button type="button" data-action="reject" :disabled="busyId === request.id" @click="act('reject', request)">
              Rechazar
            </button>
            <button
              type="button"
              class="button-primary"
              data-action="approve"
              :disabled="busyId === request.id"
              @click="act('approve', request)"
            >
              Aprobar
            </button>
          </div>
        </article>
      </section>

      <section class="list">
        <h2>Tus propuestas</h2>
        <p v-if="!pending.state.byMe.length" class="muted">No tienes propuestas esperando respuesta.</p>
        <article v-for="request in pending.state.byMe" :key="request.id" class="card request" data-test="request-by-me">
          <p>{{ describeRequest(request, auth.user.value?.id) }}</p>
          <p class="muted">Esperando a {{ request.target_owner.name }}.</p>
          <div class="actions">
            <button type="button" data-action="withdraw" :disabled="busyId === request.id" @click="act('withdraw', request)">
              Retirar
            </button>
          </div>
        </article>
      </section>
    </template>
  </section>
</template>
