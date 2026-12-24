// Changes waiting for approval (RF-4): to approve ("for me") and proposed by me.
import { computed, reactive, readonly } from 'vue'
import { api } from '../api/index.js'

const state = reactive({ forMe: [], byMe: [], loaded: false })

/** Only for tests. */
export function resetPendingRequests() {
  state.forMe = []
  state.byMe = []
  state.loaded = false
}

export function usePendingRequests() {
  async function refresh() {
    const [forMe, byMe] = await Promise.all([
      api.listRequests({ status: 'pending', for: 'me' }),
      api.listRequests({ status: 'pending', by: 'me' }),
    ])
    state.forMe = forMe.data
    state.byMe = byMe.data
    state.loaded = true
  }

  async function resolve(call, id) {
    const { data } = await call(id)
    await refresh()
    return data
  }

  return {
    state: readonly(state),
    count: computed(() => state.forMe.length),
    refresh,
    approve: (id) => resolve(api.approveRequest, id),
    reject: (id) => resolve(api.rejectRequest, id),
    withdraw: (id) => resolve(api.withdrawRequest, id),
  }
}
