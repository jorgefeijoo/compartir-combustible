<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../composables/useAuth.js'
import { safeNext } from '../router.js'

const auth = useAuth()
const route = useRoute()
const router = useRouter()

const username = ref('')
const password = ref('')
const error = ref('')
const sending = ref(false)

async function submit() {
  error.value = ''
  if (!username.value.trim() || !password.value) {
    error.value = 'Escribe tu usuario y tu contraseña.'
    return
  }
  sending.value = true
  try {
    await auth.login(username.value.trim(), password.value)
    await router.replace(safeNext(route.query.next))
  } catch (e) {
    error.value = e.message
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <section class="page login">
    <div>
      <h1>Entrar</h1>
      <p class="muted">Turnos, kilómetros y gastos del coche compartido.</p>
    </div>
    <form class="form card" novalidate @submit.prevent="submit">
      <label>
        Usuario
        <input v-model="username" name="username" autocomplete="username" autocapitalize="none" spellcheck="false" />
      </label>
      <label>
        Contraseña
        <input v-model="password" name="password" type="password" autocomplete="current-password" />
      </label>
      <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
      <button class="button button-primary" type="submit" :disabled="sending">
        {{ sending ? 'Entrando…' : 'Entrar' }}
      </button>
    </form>
  </section>
</template>
