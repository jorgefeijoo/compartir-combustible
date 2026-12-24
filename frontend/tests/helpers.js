import { createMemoryHistory } from 'vue-router'
import { createAppRouter } from '../src/router.js'
import { setSession } from '../src/composables/useAuth.js'

export const ANA = { id: 1, name: 'Ana' }
export const LUIS = { id: 2, name: 'Luis' }

/** Log Ana in (members: Ana and Luis) without calling the API. */
export function loginAsAna() {
  setSession({ id: 1, username: 'ana', name: 'Ana', members: [ANA, LUIS] })
}

export async function routerAt(path) {
  const router = createAppRouter(createMemoryHistory())
  router.push(path)
  await router.isReady()
  return router
}

export function ok(data, status = 200) {
  return { status, data, pending: status === 202, notice: status === 202 ? 'Pendiente de aprobación' : null }
}

export function shift({ id, owner = ANA, start, end, status = 'scheduled', pending = null, ...rest }) {
  return {
    id,
    owner,
    start,
    end,
    status,
    departure: null,
    return: null,
    distance_km: null,
    pending_request_id: pending,
    editable: status === 'scheduled',
    ...rest,
  }
}
