<script setup>
import { RouterLink, RouterView, useRouter } from 'vue-router'
import PendingRequestsBadge from './components/PendingRequestsBadge.vue'
import { useAuth } from './composables/useAuth.js'

const auth = useAuth()
const router = useRouter()

const tabs = [
  { to: '/', label: 'Calendario' },
  { to: '/refuels', label: 'Repostajes' },
  { to: '/summary', label: 'Resumen' },
  { to: '/history', label: 'Historial' },
]

async function logout() {
  await auth.logout()
  await router.replace({ name: 'login' })
}
</script>

<template>
  <div class="app">
    <header class="app-header">
      <span class="app-title">Compartir combustible</span>
      <div v-if="auth.user.value" class="header-actions">
        <PendingRequestsBadge />
        <span class="muted header-user">{{ auth.user.value.name }}</span>
        <button type="button" class="button-small" @click="logout">Salir</button>
      </div>
    </header>
    <main class="app-main">
      <RouterView />
    </main>
    <nav v-if="auth.user.value" class="tabbar" aria-label="Secciones">
      <RouterLink v-for="tab in tabs" :key="tab.to" :to="tab.to" class="tab">{{ tab.label }}</RouterLink>
    </nav>
  </div>
</template>
