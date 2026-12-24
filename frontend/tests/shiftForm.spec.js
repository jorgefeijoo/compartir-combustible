import { describe, it, expect, vi, beforeEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { api, ApiError } from '../src/api/index.js'
import { resetAuthState } from '../src/composables/useAuth.js'
import ShiftForm from '../src/components/ShiftForm.vue'
import { ANA, LUIS, loginAsAna, ok, routerAt, shift } from './helpers.js'

vi.mock('../src/api/index.js', async (importOriginal) => {
  const actual = await importOriginal()
  return { ...actual, api: { createShift: vi.fn(), updateShift: vi.fn(), me: vi.fn() } }
})

beforeEach(() => {
  vi.clearAllMocks()
  resetAuthState()
  loginAsAna()
})

async function mountForm(props = {}) {
  const router = await routerAt('/shifts/new')
  const wrapper = mount(ShiftForm, { props: { initialDate: '2027-01-10', ...props }, global: { plugins: [router] } })
  return wrapper
}

async function fill(wrapper, start, end) {
  await wrapper.find('input[name="start"]').setValue(start)
  await wrapper.find('input[name="end"]').setValue(end)
}

async function submit(wrapper) {
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

describe('ShiftForm', () => {
  it('ca_2_2: shows the validation error without calling the API', async () => {
    const wrapper = await mountForm()
    await fill(wrapper, '2027-01-10T14:00', '2027-01-10T08:00')

    await submit(wrapper)

    expect(api.createShift).not.toHaveBeenCalled()
    expect(wrapper.find('[data-error="end"]').text()).toBe('La hora de fin debe ser posterior a la de inicio')
    expect(wrapper.find('input[name="end"]').attributes('aria-invalid')).toBe('true')
  })

  it('ca_2_1: creates an own shift and tells the parent it was saved', async () => {
    const created = shift({ id: 5, start: '2027-01-10T08:00:00+01:00', end: '2027-01-10T14:00:00+01:00' })
    api.createShift.mockResolvedValue(ok(created, 201))
    const wrapper = await mountForm()
    await fill(wrapper, '2027-01-10T08:00', '2027-01-10T14:00')

    await submit(wrapper)

    expect(api.createShift).toHaveBeenCalledWith({ owner: ANA.id, start: '2027-01-10T08:00', end: '2027-01-10T14:00' })
    expect(wrapper.emitted('saved')[0]).toEqual([created])
  })

  it('ca_2_3: shows the message of the backend on a 409', async () => {
    api.createShift.mockRejectedValue(
      new ApiError(409, 'SHIFT_OVERLAP', 'Se solapa con el turno de Luis el 10/01/2027 de 10:00 a 12:00.'),
    )
    const wrapper = await mountForm()
    await fill(wrapper, '2027-01-10T11:00', '2027-01-10T13:00')

    await submit(wrapper)

    expect(wrapper.find('[role="alert"]').text()).toBe('Se solapa con el turno de Luis el 10/01/2027 de 10:00 a 12:00.')
    expect(wrapper.emitted('saved')).toBeUndefined()
  })

  it('ca_4_1: creating for the other person shows the pending notice on a 202', async () => {
    const request = { id: 7, action: 'create', status: 'pending', target_owner: LUIS }
    api.createShift.mockResolvedValue(ok(request, 202))
    const wrapper = await mountForm()
    await wrapper.find(`input[name="owner"][value="${LUIS.id}"]`).setValue(true)
    await fill(wrapper, '2027-01-10T08:00', '2027-01-10T14:00')

    await submit(wrapper)

    expect(api.createShift).toHaveBeenCalledWith({ owner: LUIS.id, start: '2027-01-10T08:00', end: '2027-01-10T14:00' })
    expect(wrapper.find('[role="status"]').text()).toBe('Pendiente de aprobación: Luis tiene que aprobarlo.')
    expect(wrapper.emitted('pending')[0]).toEqual([request])
  })

  it('ca_3_1: edits an existing shift with its current times prefilled', async () => {
    const current = shift({ id: 4, start: '2027-01-10T08:00:00+01:00', end: '2027-01-10T14:00:00+01:00' })
    api.updateShift.mockResolvedValue(ok({ ...current, end: '2027-01-10T15:00:00+01:00' }))
    const wrapper = await mountForm({ shift: current })

    expect(wrapper.find('input[name="start"]').element.value).toBe('2027-01-10T08:00')
    expect(wrapper.find('input[name="owner"]').exists()).toBe(false)
    await wrapper.find('input[name="end"]').setValue('2027-01-10T15:00')
    await submit(wrapper)

    expect(api.updateShift).toHaveBeenCalledWith(4, { start: '2027-01-10T08:00', end: '2027-01-10T15:00' })
    expect(wrapper.emitted('saved')).toHaveLength(1)
  })

  it('ca_4_1: editing the other persons shift is left pending', async () => {
    const current = shift({ id: 4, owner: LUIS, start: '2027-01-10T08:00:00+01:00', end: '2027-01-10T14:00:00+01:00' })
    api.updateShift.mockResolvedValue(ok({ id: 8, action: 'update', status: 'pending', target_owner: LUIS }, 202))
    const wrapper = await mountForm({ shift: current })

    await submit(wrapper)

    expect(wrapper.find('[role="status"]').text()).toBe('Pendiente de aprobación: Luis tiene que aprobarlo.')
  })
})
