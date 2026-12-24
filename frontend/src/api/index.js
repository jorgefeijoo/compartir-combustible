// One function per endpoint of the REST API (plan, section 4). No business logic here.
import { request } from './client.js'

export { ApiError, PENDING_NOTICE } from './client.js'

function toFormData(fields) {
  const form = new FormData()
  for (const [key, value] of Object.entries(fields)) {
    if (value === undefined || value === null) continue
    if (value instanceof Blob) form.append(key, value, value.name || `${key}.jpg`)
    else form.append(key, String(value))
  }
  return form
}

function withOptionalFile(fields, fileKey) {
  return fields[fileKey] instanceof Blob ? { form: toFormData(fields) } : { json: fields }
}

export const api = {
  // RF-11
  login: (username, password) => request('POST', '/auth/login', { json: { username, password } }),
  logout: () => request('POST', '/auth/logout'),
  me: () => request('GET', '/auth/me'),

  // RF-1…RF-3 (and RF-4 when the shift belongs to the other person: 202)
  listShifts: (from, to) => request('GET', '/shifts', { query: { from, to } }),
  getShift: (id) => request('GET', `/shifts/${id}`),
  createShift: ({ owner, start, end }) => request('POST', '/shifts', { json: { owner, start, end } }),
  updateShift: (id, { start, end }) => request('PATCH', `/shifts/${id}`, { json: { start, end } }),
  deleteShift: (id) => request('DELETE', `/shifts/${id}`),

  // RF-4
  listRequests: (query) => request('GET', '/shift-requests', { query }),
  approveRequest: (id) => request('POST', `/shift-requests/${id}/approve`),
  rejectRequest: (id) => request('POST', `/shift-requests/${id}/reject`),
  withdrawRequest: (id) => request('POST', `/shift-requests/${id}/withdraw`),

  // RF-5, RF-6
  registerDeparture: (id, km, photo) =>
    request('POST', `/shifts/${id}/departure`, { form: toFormData({ km, photo }) }),
  registerReturn: (id, km, photo) => request('POST', `/shifts/${id}/return`, { form: toFormData({ km, photo }) }),

  // RF-7
  listRefuels: () => request('GET', '/refuels'),
  createRefuel: (fields) => request('POST', '/refuels', withOptionalFile(fields, 'ticket_photo')),
  updateRefuel: (id, fields) => request('PATCH', `/refuels/${id}`, withOptionalFile(fields, 'ticket_photo')),
  deleteRefuel: (id) => request('DELETE', `/refuels/${id}`),

  // RF-8…RF-10
  getSummary: () => request('GET', '/summary'),
  settle: (expectedBalance) => request('POST', '/settlements', { json: { expected_balance: expectedBalance } }),
  listSettlements: () => request('GET', '/settlements'),
  getSettlement: (id) => request('GET', `/settlements/${id}`),
}
