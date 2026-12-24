import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { api, ApiError, PENDING_NOTICE } from '../src/api/index.js'

function reply(status, body) {
  return { status, ok: status >= 200 && status < 300, json: async () => body }
}

function lastCall() {
  const [url, options] = fetch.mock.calls.at(-1)
  return { url, options }
}

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn())
  document.cookie = 'csrftoken=token-123'
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('api client', () => {
  it('returns the data of a 200 response', async () => {
    fetch.mockResolvedValue(reply(200, [{ id: 1 }]))

    const result = await api.listShifts('2027-01-01', '2027-01-31')

    expect(result).toEqual({ status: 200, data: [{ id: 1 }], pending: false, notice: null })
    expect(lastCall().url).toBe('/api/v1/shifts?from=2027-01-01&to=2027-01-31')
    expect(lastCall().options.method).toBe('GET')
    expect(lastCall().options.headers['X-CSRFToken']).toBeUndefined()
  })

  it('translates a 202 into "Pendiente de aprobación"', async () => {
    fetch.mockResolvedValue(reply(202, { id: 7, status: 'pending' }))

    const result = await api.createShift({ owner: 2, start: '2027-01-10T08:00', end: '2027-01-10T14:00' })

    expect(result.pending).toBe(true)
    expect(result.notice).toBe(PENDING_NOTICE)
    expect(PENDING_NOTICE).toBe('Pendiente de aprobación')
  })

  it('sends JSON with the CSRF token on writes', async () => {
    fetch.mockResolvedValue(reply(201, { id: 1 }))

    await api.createShift({ owner: 1, start: '2027-01-10T08:00', end: '2027-01-10T14:00' })

    const { url, options } = lastCall()
    expect(url).toBe('/api/v1/shifts')
    expect(options.method).toBe('POST')
    expect(options.headers['Content-Type']).toBe('application/json')
    expect(options.headers['X-CSRFToken']).toBe('token-123')
    expect(JSON.parse(options.body)).toEqual({ owner: 1, start: '2027-01-10T08:00', end: '2027-01-10T14:00' })
    expect(options.credentials).toBe('same-origin')
  })

  it('returns null data for a 204', async () => {
    fetch.mockResolvedValue(reply(204, undefined))

    const result = await api.deleteShift(5)

    expect(result).toEqual({ status: 204, data: null, pending: false, notice: null })
    expect(lastCall().options.method).toBe('DELETE')
  })

  it('throws the backend error of a 400 with its fields', async () => {
    fetch.mockResolvedValue(
      reply(400, { code: 'VALIDATION_ERROR', message: 'Hay datos incorrectos.', fields: { amount: ['Mal'] } }),
    )

    const error = await api.createRefuel({ amount: '0' }).catch((e) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(400)
    expect(error.code).toBe('VALIDATION_ERROR')
    expect(error.message).toBe('Hay datos incorrectos.')
    expect(error.fields).toEqual({ amount: ['Mal'] })
  })

  it('throws the backend message of a 409', async () => {
    fetch.mockResolvedValue(reply(409, { code: 'SHIFT_OVERLAP', message: 'Se solapa con el turno de Luis.', fields: {} }))

    const error = await api.createShift({ start: 'a', end: 'b' }).catch((e) => e)

    expect(error.status).toBe(409)
    expect(error.code).toBe('SHIFT_OVERLAP')
    expect(error.message).toBe('Se solapa con el turno de Luis.')
  })

  it('uses a Spanish message when the error has no JSON body', async () => {
    fetch.mockResolvedValue({ status: 502, ok: false, json: async () => { throw new Error('html') } })

    const error = await api.getSummary().catch((e) => e)

    expect(error.status).toBe(502)
    expect(error.message).toBe('Ha ocurrido un error inesperado. Inténtalo de nuevo.')
  })

  it('reports a network failure in Spanish', async () => {
    fetch.mockRejectedValue(new TypeError('Failed to fetch'))

    const error = await api.getSummary().catch((e) => e)

    expect(error.code).toBe('NETWORK_ERROR')
    expect(error.message).toBe('No hay conexión con el servidor. Inténtalo de nuevo.')
  })

  it('uploads km and photo as multipart form data', async () => {
    fetch.mockResolvedValue(reply(200, { id: 3, warnings: [] }))
    const photo = new File(['jpeg'], 'km.jpg', { type: 'image/jpeg' })

    await api.registerDeparture(3, 81230, photo)

    const { url, options } = lastCall()
    expect(url).toBe('/api/v1/shifts/3/departure')
    expect(options.body).toBeInstanceOf(FormData)
    expect(options.body.get('km')).toBe('81230')
    expect(options.body.get('photo').name).toBe('km.jpg')
    expect(options.headers['Content-Type']).toBeUndefined()
  })

  it('sends a refuel with ticket as multipart and without ticket as JSON', async () => {
    fetch.mockResolvedValue(reply(201, { id: 1 }))
    const fields = { date: '2027-01-10', amount: '52.30', liters: '34.10', paid_by: 1 }

    await api.createRefuel(fields)
    expect(lastCall().options.headers['Content-Type']).toBe('application/json')

    await api.createRefuel({ ...fields, ticket_photo: new File(['x'], 't.jpg', { type: 'image/jpeg' }) })
    expect(lastCall().options.body).toBeInstanceOf(FormData)
  })

  it('sends the confirmed balance when settling', async () => {
    fetch.mockResolvedValue(reply(201, { id: 1 }))
    const balance = { debtor: 1, creditor: 2, amount: '30.43' }

    await api.settle(balance)

    expect(lastCall().url).toBe('/api/v1/settlements')
    expect(JSON.parse(lastCall().options.body)).toEqual({ expected_balance: balance })
  })

  it('skips empty query parameters', async () => {
    fetch.mockResolvedValue(reply(200, []))

    await api.listRequests({ status: 'pending', for: 'me', by: undefined })

    expect(lastCall().url).toBe('/api/v1/shift-requests?status=pending&for=me')
  })
})
