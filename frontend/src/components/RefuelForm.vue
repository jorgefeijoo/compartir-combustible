<script setup>
import { computed, reactive, ref } from 'vue'
import { api } from '../api/index.js'
import { useAuth } from '../composables/useAuth.js'
import { todayKey } from '../utils/dates.js'
import { toDecimalInput } from '../utils/format.js'
import { shrinkImage } from '../utils/image.js'
import { isValid, normalizeDecimal, validateRefuelForm } from '../utils/validation.js'

const props = defineProps({
  /** Existing refuel to edit; null to register a new one. */
  refuel: { type: Object, default: null },
})
const emit = defineEmits(['saved', 'cancel'])

const auth = useAuth()
const editing = computed(() => props.refuel !== null)

const form = reactive({
  date: props.refuel?.date ?? todayKey(),
  amount: toDecimalInput(props.refuel?.amount),
  liters: toDecimalInput(props.refuel?.liters),
  paidBy: props.refuel?.paid_by.id ?? auth.user.value?.id ?? null,
  ticket: null,
})
const errors = ref({})
const error = ref('')
const sending = ref(false)

// API field name -> form field name
const FIELD_NAMES = { paid_by: 'paidBy', ticket_photo: 'ticket' }

function onTicket(event) {
  form.ticket = event.target.files?.[0] ?? null
}

async function submit() {
  error.value = ''
  errors.value = validateRefuelForm(form)
  if (!isValid(errors.value)) return

  sending.value = true
  try {
    const payload = {
      date: form.date,
      amount: normalizeDecimal(form.amount),
      liters: normalizeDecimal(form.liters),
      paid_by: form.paidBy,
    }
    if (form.ticket) payload.ticket_photo = await shrinkImage(form.ticket) // optional (CA-7.1)
    const { data } = editing.value ? await api.updateRefuel(props.refuel.id, payload) : await api.createRefuel(payload)
    emit('saved', data)
  } catch (e) {
    error.value = e.message
    errors.value = Object.fromEntries(
      Object.entries(e.fields ?? {}).map(([key, value]) => [FIELD_NAMES[key] ?? key, [].concat(value)[0]]),
    )
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <form class="form" novalidate @submit.prevent="submit">
    <label>
      Fecha
      <input v-model="form.date" type="date" name="date" :aria-invalid="errors.date ? 'true' : 'false'" />
    </label>
    <p v-if="errors.date" class="field-error" data-error="date">{{ errors.date }}</p>

    <div class="two-columns">
      <div class="form-field">
        <label>
          Importe (€)
          <input v-model="form.amount" name="amount" inputmode="decimal" placeholder="52,30" :aria-invalid="errors.amount ? 'true' : 'false'" />
        </label>
        <p v-if="errors.amount" class="field-error" data-error="amount">{{ errors.amount }}</p>
      </div>
      <div class="form-field">
        <label>
          Litros
          <input v-model="form.liters" name="liters" inputmode="decimal" placeholder="34,10" :aria-invalid="errors.liters ? 'true' : 'false'" />
        </label>
        <p v-if="errors.liters" class="field-error" data-error="liters">{{ errors.liters }}</p>
      </div>
    </div>

    <fieldset class="choice">
      <legend>¿Quién ha pagado?</legend>
      <label v-for="member in auth.members.value" :key="member.id" class="radio" :class="`person-${auth.memberIndex(member.id)}`">
        <input v-model="form.paidBy" type="radio" name="paid_by" :value="member.id" />
        {{ member.name }}
      </label>
    </fieldset>
    <p v-if="errors.paidBy" class="field-error" data-error="paidBy">{{ errors.paidBy }}</p>

    <label>
      Foto del ticket (opcional)
      <input name="ticket_photo" type="file" accept="image/*" @change="onTicket" />
    </label>
    <p v-if="errors.ticket" class="field-error" data-error="ticket">{{ errors.ticket }}</p>

    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>

    <div class="actions">
      <button type="button" @click="emit('cancel')">Cancelar</button>
      <button class="button-primary" type="submit" :disabled="sending">{{ sending ? 'Guardando…' : 'Guardar' }}</button>
    </div>
  </form>
</template>
