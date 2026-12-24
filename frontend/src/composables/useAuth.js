// Session state shared by the whole app (RF-11).
import { computed, reactive, readonly } from 'vue'
import { api } from '../api/index.js'

const state = reactive({ user: null, members: [], checked: false })

/** Store the session returned by the API (/auth/me or /auth/login). */
export function setSession(data) {
  state.user = { id: data.id, username: data.username, name: data.name }
  state.members = data.members ?? []
  state.checked = true
}

function clear() {
  state.user = null
  state.members = []
  state.checked = true
}

/** Only for tests: forget the session. */
export function resetAuthState() {
  state.user = null
  state.members = []
  state.checked = false
}

export function useAuth() {
  return {
    state: readonly(state),
    user: computed(() => state.user),
    members: computed(() => state.members),
    /** The other person of the car. */
    partner: computed(() => state.members.find((member) => member.id !== state.user?.id) ?? null),
    /** 0 or 1: used to give each person a stable color. */
    memberIndex: (id) => Math.max(0, state.members.findIndex((member) => member.id === id)),
    async fetchMe() {
      try {
        const { data } = await api.me()
        setSession(data)
      } catch {
        clear()
      }
    },
    async login(username, password) {
      const { data } = await api.login(username, password)
      setSession(data)
    },
    async logout() {
      try {
        await api.logout()
      } finally {
        clear()
      }
    },
  }
}
