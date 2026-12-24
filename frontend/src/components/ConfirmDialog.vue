<script setup>
import { onBeforeUnmount, onMounted, ref, useId } from 'vue'

const props = defineProps({
  title: { type: String, required: true },
  confirmLabel: { type: String, default: 'Confirmar' },
  cancelLabel: { type: String, default: 'Cancelar' },
  /** While the action runs: buttons disabled and the dialog cannot be dismissed. */
  busy: { type: Boolean, default: false },
  danger: { type: Boolean, default: false },
})
const emit = defineEmits(['confirm', 'cancel'])

const titleId = useId()
const dialog = ref(null)
const cancelButton = ref(null)
let previousFocus = null

function cancel() {
  if (!props.busy) emit('cancel')
}

function onKeydown(event) {
  if (event.key === 'Escape') {
    cancel()
    return
  }
  if (event.key !== 'Tab' || !dialog.value) return
  // Keep the focus inside the dialog while it is open.
  const focusable = [...dialog.value.querySelectorAll('button:not([disabled]), a[href], input, select, textarea')]
  if (!focusable.length) return
  const first = focusable[0]
  const last = focusable.at(-1)
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

onMounted(() => {
  previousFocus = document.activeElement
  cancelButton.value?.focus() // the safe option gets the focus first
  document.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
  previousFocus?.focus?.()
})
</script>

<template>
  <div class="dialog-backdrop" @click.self="cancel">
    <div ref="dialog" class="dialog card" role="dialog" aria-modal="true" :aria-labelledby="titleId">
      <h2 :id="titleId">{{ title }}</h2>
      <slot />
      <div class="actions">
        <button ref="cancelButton" type="button" data-action="cancel" :disabled="busy" @click="cancel">
          {{ cancelLabel }}
        </button>
        <button
          type="button"
          :class="danger ? 'button-danger' : 'button-primary'"
          data-action="confirm"
          :disabled="busy"
          @click="emit('confirm')"
        >
          {{ busy ? 'Un momento…' : confirmLabel }}
        </button>
      </div>
    </div>
  </div>
</template>
