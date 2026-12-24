import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from './composables/useAuth.js'

export const routes = [
  { path: '/login', name: 'login', component: () => import('./views/LoginView.vue'), meta: { public: true } },
  { path: '/', name: 'calendar', component: () => import('./views/CalendarView.vue') },
  { path: '/day/:date', name: 'day', component: () => import('./views/DayView.vue'), props: true },
  { path: '/shifts/new', name: 'shift-new', component: () => import('./views/ShiftView.vue') },
  { path: '/shifts/:id', name: 'shift', component: () => import('./views/ShiftView.vue'), props: true },
  { path: '/requests', name: 'requests', component: () => import('./views/RequestsView.vue') },
  { path: '/refuels', name: 'refuels', component: () => import('./views/RefuelView.vue') },
  { path: '/summary', name: 'summary', component: () => import('./views/SummaryView.vue') },
  { path: '/history', name: 'history', component: () => import('./views/HistoryView.vue') },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

/** Only local paths are accepted as ?next= targets (no open redirects). */
export function safeNext(next) {
  return typeof next === 'string' && next.startsWith('/') && !next.startsWith('//') ? next : '/'
}

export function createAppRouter(history = createWebHistory()) {
  const router = createRouter({ history, routes })

  // RF-11: every page but the login needs a session of one of the two people.
  router.beforeEach(async (to) => {
    const auth = useAuth()
    if (!auth.state.checked) await auth.fetchMe()
    if (to.meta.public) return auth.user.value ? safeNext(to.query.next) : true
    if (!auth.user.value) return { name: 'login', query: { next: to.fullPath } }
    return true
  })

  return router
}
