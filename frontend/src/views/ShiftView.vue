<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { api } from '../api/index.js'
import OdometerForm from '../components/OdometerForm.vue'
import ShiftForm from '../components/ShiftForm.vue'
import { useAuth } from '../composables/useAuth.js'
import { dateKey, formatDayTitle, formatRange, todayKey } from '../utils/dates.js'

const props = defineProps({
  /** Shift id from the route; absent on /shifts/new. */
  id: { type: String, default: '' },
})

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const STATUS_LABELS = { scheduled: 'Programado', in_progress: 'En curso', completed: 'Completado' }

const isNew = computed(() => !props.id)
const newDate = computed(() => (typeof route.query.date === 'string' ? route.query.date : todayKey()))
const shift = ref(null)
const error = ref('')
const notice = ref('')
const editing = ref(false)
const confirmingDelete = ref(false)
const kmWarnings = ref([])

const isMine = computed(() => shift.value?.owner.id === auth.user.value?.id)
const shiftDay = computed(() => (shift.value ? dateKey(new Date(shift.value.start)) : newDate.value))

async function load() {
  if (isNew.value) return
  error.value = ''
  try {
    shift.value = (await api.getShift(props.id)).data
  } catch (e) {
    error.value = e.message
  }
}

watch(() => props.id, load, { immediate: true })

function onCreated(created) {
  router.push(`/shifts/${created.id}`)
}

function onSaved(updated) {
  shift.value = updated
  editing.value = false
  notice.value = 'Turno actualizado.'
}

async function onPending(request) {
  editing.value = false
  notice.value = `Pendiente de aprobación: ${request.target_owner.name} tiene que aprobarlo.`
  await load()
}

function onKmSaved(updated) {
  const { warnings, ...rest } = updated
  shift.value = rest
  kmWarnings.value = warnings ?? [] // CA-5.2: keep the warning visible after saving
  notice.value = ''
}

async function remove() {
  error.value = ''
  try {
    const result = await api.deleteShift(shift.value.id)
    confirmingDelete.value = false
    if (result.pending) {
      await onPending(result.data)
    } else {
      await router.push(`/day/${shiftDay.value}`)
    }
  } catch (e) {
    error.value = e.message
  }
}
</script>

<template>
  <section class="page">
    <div class="page-head">
      <RouterLink class="back" :to="`/day/${shiftDay}`">‹ {{ formatDayTitle(shiftDay) }}</RouterLink>
      <h1>{{ isNew ? 'Nuevo turno' : 'Turno' }}</h1>
    </div>

    <div v-if="isNew" class="card">
      <ShiftForm :initial-date="newDate" @saved="onCreated" @pending="() => {}" @cancel="router.back()" />
    </div>

    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <p v-if="notice" class="alert alert-warning" role="status">{{ notice }}</p>

    <template v-if="!isNew && shift">
      <article class="card detail" :class="`person-${auth.memberIndex(shift.owner.id)}`" data-test="shift-detail">
        <div class="shift-main">
          <span class="shift-time">{{ formatRange(shift.start, shift.end) }}</span>
          <span class="shift-owner">{{ shift.owner.name }}</span>
        </div>
        <div class="shift-meta">
          <span class="muted">{{ STATUS_LABELS[shift.status] }}</span>
          <span v-if="shift.pending_request_id" class="badge">Cambio pendiente de aprobación</span>
          <span v-else class="chip">Confirmado</span>
        </div>
        <dl class="readings">
          <div v-if="shift.departure">
            <dt>Salida</dt>
            <dd>{{ shift.departure.km.toLocaleString('es-ES') }} km</dd>
            <img v-if="shift.departure.photo_url" :src="shift.departure.photo_url" alt="Cuentakilómetros al salir" loading="lazy" />
          </div>
          <div v-if="shift.return">
            <dt>Vuelta</dt>
            <dd>{{ shift.return.km.toLocaleString('es-ES') }} km · {{ shift.distance_km }} km recorridos</dd>
            <img v-if="shift.return.photo_url" :src="shift.return.photo_url" alt="Cuentakilómetros al volver" loading="lazy" />
          </div>
        </dl>
      </article>

      <div v-if="shift.editable && !editing && !confirmingDelete" class="actions">
        <button type="button" @click="editing = true">Editar</button>
        <button type="button" class="button-danger" @click="confirmingDelete = true">Eliminar</button>
      </div>

      <div v-if="confirmingDelete" class="card form" role="group" aria-label="Confirmar eliminación">
        <p>¿Eliminar este turno?<span v-if="!isMine"> {{ shift.owner.name }} tendrá que aprobarlo.</span></p>
        <div class="actions">
          <button type="button" @click="confirmingDelete = false">Cancelar</button>
          <button type="button" class="button-danger" @click="remove">Sí, eliminar</button>
        </div>
      </div>

      <div v-if="editing" class="card">
        <ShiftForm :shift="shift" @saved="onSaved" @pending="onPending" @cancel="editing = false" />
      </div>

      <p v-for="warning in kmWarnings" :key="warning.code" class="alert alert-warning" role="status">
        Guardado. {{ warning.message }}
      </p>

      <template v-if="!editing && !confirmingDelete && shift.status !== 'completed'">
        <div v-if="isMine" class="card">
          <OdometerForm
            :key="shift.status"
            :shift-id="shift.id"
            :mode="shift.status === 'scheduled' ? 'departure' : 'return'"
            :min-km="shift.departure?.km ?? null"
            @saved="onKmSaved"
          />
        </div>
        <p v-else class="muted">Solo {{ shift.owner.name }} puede registrar los km de este turno.</p>
      </template>
    </template>
  </section>
</template>
