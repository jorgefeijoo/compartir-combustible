<script setup>
import { computed, reactive, ref } from 'vue'
import { api } from '../api/index.js'
import { useAuth } from '../composables/useAuth.js'
import { toLocalInput } from '../utils/dates.js'
import { isValid, validateShiftForm } from '../utils/validation.js'

const props = defineProps({
  /** Existing shift to edit; null to create a new one. */
  shift: { type: Object, default: null },
  /** "YYYY-MM-DD" proposed for a new shift. */
  initialDate: { type: String, default: '' },
})
const emit = defineEmits(['saved', 'pending', 'cancel'])

const auth = useAuth()
const editing = computed(() => props.shift !== null)

const form = reactive({
  owner: props.shift?.owner.id ?? auth.user.value?.id,
  start: props.shift ? toLocalInput(props.shift.start) : props.initialDate ? `${props.initialDate}T09:00` : '',
  end: props.shift ? toLocalInput(props.shift.end) : props.initialDate ? `${props.initialDate}T10:00` : '',
})
const errors = ref({})
const error = ref('')
const notice = ref('')
const sending = ref(false)

const forSomeoneElse = computed(() => form.owner !== auth.user.value?.id)
const ownerName = computed(() => auth.members.value.find((member) => member.id === form.owner)?.name ?? '')

function firstMessages(fields = {}) {
  return Object.fromEntries(Object.entries(fields).map(([key, messages]) => [key, [].concat(messages)[0]]))
}

async function submit() {
  error.value = ''
  notice.value = ''
  errors.value = validateShiftForm(form)
  if (!isValid(errors.value)) return

  sending.value = true
  try {
    const result = editing.value
      ? await api.updateShift(props.shift.id, { start: form.start, end: form.end })
      : await api.createShift({ owner: form.owner, start: form.start, end: form.end })
    if (result.pending) {
      // RF-4: the other person has to approve it.
      notice.value = `${result.notice}: ${result.data.target_owner.name} tiene que aprobarlo.`
      emit('pending', result.data)
    } else {
      emit('saved', result.data)
    }
  } catch (e) {
    error.value = e.message
    errors.value = firstMessages(e.fields)
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <form class="form" novalidate @submit.prevent="submit">
    <fieldset v-if="!editing" class="choice">
      <legend>¿Para quién es el turno?</legend>
      <label v-for="member in auth.members.value" :key="member.id" class="radio" :class="`person-${auth.memberIndex(member.id)}`">
        <input v-model="form.owner" type="radio" name="owner" :value="member.id" />
        {{ member.id === auth.user.value?.id ? `Para mí (${member.name})` : `Para ${member.name}` }}
      </label>
      <p v-if="forSomeoneElse" class="muted hint">{{ ownerName }} tendrá que aprobarlo.</p>
    </fieldset>

    <label>
      Inicio
      <input v-model="form.start" type="datetime-local" name="start" :aria-invalid="errors.start ? 'true' : 'false'" />
    </label>
    <p v-if="errors.start" class="field-error" data-error="start">{{ errors.start }}</p>

    <label>
      Fin
      <input v-model="form.end" type="datetime-local" name="end" :aria-invalid="errors.end ? 'true' : 'false'" />
    </label>
    <p v-if="errors.end" class="field-error" data-error="end">{{ errors.end }}</p>

    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <p v-if="notice" class="alert alert-warning" role="status">{{ notice }}</p>

    <div class="actions">
      <button type="button" @click="emit('cancel')">Cancelar</button>
      <button class="button-primary" type="submit" :disabled="sending">{{ sending ? 'Guardando…' : 'Guardar' }}</button>
    </div>
  </form>
</template>
