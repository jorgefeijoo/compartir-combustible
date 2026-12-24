// Low-level HTTP client: same-origin session cookie + CSRF token, uniform errors.

export const PENDING_NOTICE = 'Pendiente de aprobación'

const BASE_URL = '/api/v1'
const UNSAFE_METHODS = ['POST', 'PUT', 'PATCH', 'DELETE']
const GENERIC_MESSAGE = 'Ha ocurrido un error inesperado. Inténtalo de nuevo.'
const NETWORK_MESSAGE = 'No hay conexión con el servidor. Inténtalo de nuevo.'
const FALLBACK_MESSAGES = {
  401: 'Tienes que iniciar sesión.',
  403: 'No tienes permiso para realizar esta acción.',
  404: 'No se ha encontrado lo que buscas.',
  413: 'El archivo es demasiado grande.',
}

/** Error answered by the API: { code, message (Spanish), fields }. */
export class ApiError extends Error {
  constructor(status, code, message, fields = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields
  }
}

function readCookie(name) {
  const row = document.cookie.split('; ').find((item) => item.startsWith(`${name}=`))
  return row ? decodeURIComponent(row.slice(name.length + 1)) : ''
}

function buildUrl(path, query) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== null && value !== '') params.append(key, value)
  }
  const search = params.toString()
  return `${BASE_URL}${path}${search ? `?${search}` : ''}`
}

/**
 * Perform a request and return { status, data, pending, notice }.
 * A 202 means the change waits for the other person's approval.
 * Throws ApiError for any non-2xx answer or network failure.
 */
export async function request(method, path, { json, form, query } = {}) {
  const headers = { Accept: 'application/json' }
  let body
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(json)
  } else if (form) {
    body = form // the browser sets the multipart boundary itself
  }
  if (UNSAFE_METHODS.includes(method)) {
    const token = readCookie('csrftoken')
    if (token) headers['X-CSRFToken'] = token
  }

  let response
  try {
    response = await fetch(buildUrl(path, query), { method, headers, body, credentials: 'same-origin' })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', NETWORK_MESSAGE)
  }

  const data = response.status === 204 ? null : await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(
      response.status,
      data?.code ?? 'HTTP_ERROR',
      data?.message ?? FALLBACK_MESSAGES[response.status] ?? GENERIC_MESSAGE,
      data?.fields ?? {},
    )
  }
  const pending = response.status === 202
  return { status: response.status, data, pending, notice: pending ? PENDING_NOTICE : null }
}
