<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { api } from '../api/index.js'
import { shrinkImage } from '../utils/image.js'
import { isValid, validateOdometerForm } from '../utils/validation.js'

const props = defineProps({
  shiftId: { type: Number, required: true },
  /** "departure" (RF-5) or "return" (RF-6). */
  mode: { type: String, required: true },
  /** Km of the departure, shown as a hint when registering the return. */
  minKm: { type: Number, default: null },
})
const emit = defineEmits(['saved'])

const km = ref('')
const photo = ref(null)
const previewUrl = ref('')
const errors = ref({})
const error = ref('')
const warnings = ref([])
const sending = ref(false)

const isDeparture = computed(() => props.mode === 'departure')

function releasePreview() {
  if (previewUrl.value) URL.revokeObjectURL?.(previewUrl.value)
  previewUrl.value = ''
}

function onPhoto(event) {
  const [file] = event.target.files ?? []
  photo.value = file ?? null
  releasePreview()
  try {
    previewUrl.value = file ? URL.createObjectURL(file) : ''
  } catch {
    previewUrl.value = '' // the preview is optional
  }
}

onBeforeUnmount(releasePreview)

async function submit() {
  error.value = ''
  warnings.value = []
  errors.value = validateOdometerForm({ km: km.value, photo: photo.value })
  if (!isValid(errors.value)) return

  sending.value = true
  try {
    const image = await shrinkImage(photo.value)
    const register = isDeparture.value ? api.registerDeparture : api.registerReturn
    const { data } = await register(props.shiftId, Number(km.value), image)
    warnings.value = data.warnings ?? [] // CA-5.2: saved anyway, the gap is only a warning
    emit('saved', data)
  } catch (e) {
    error.value = e.message
    errors.value = Object.fromEntries(Object.entries(e.fields ?? {}).map(([key, value]) => [key, [].concat(value)[0]]))
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <form class="form" novalidate @submit.prevent="submit">
    <h2>{{ isDeparture ? 'Salida' : 'Vuelta' }}</h2>
    <label>
      Km del cuentakilómetros
      <input
        v-model="km"
        name="km"
        inputmode="numeric"
        autocomplete="off"
        :placeholder="minKm != null ? `Al menos ${minKm.toLocaleString('es-ES')}` : 'Por ejemplo, 81230'"
        :aria-invalid="errors.km ? 'true' : 'false'"
      />
    </label>
    <p v-if="errors.km" class="field-error" data-error="km">{{ errors.km }}</p>

    <label>
      Foto del cuentakilómetros
      <!-- No "capture" attribute: the phone offers both the camera and the gallery (RNF-3). -->
      <input name="photo" type="file" accept="image/*" :aria-invalid="errors.photo ? 'true' : 'false'" @change="onPhoto" />
    </label>
    <p v-if="errors.photo" class="field-error" data-error="photo">{{ errors.photo }}</p>
    <img v-if="previewUrl" :src="previewUrl" class="photo-preview" alt="Vista previa de la foto" />

    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <p v-for="warning in warnings" :key="warning.code" class="alert alert-warning" role="status">{{ warning.message }}</p>

    <button class="button-primary" type="submit" :disabled="sending">
      {{ sending ? 'Guardando…' : isDeparture ? 'Registrar salida' : 'Registrar vuelta' }}
    </button>
  </form>
</template>
