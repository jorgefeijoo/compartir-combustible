import { describe, it, expect, vi, beforeEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { api, ApiError } from '../src/api/index.js'
import { resetAuthState } from '../src/composables/useAuth.js'
import { shrinkImage } from '../src/utils/image.js'
import RefuelForm from '../src/components/RefuelForm.vue'
import RefuelView from '../src/views/RefuelView.vue'
import { ANA, LUIS, loginAsAna, ok, routerAt } from './helpers.js'

vi.mock('../src/api/index.js', async (importOriginal) => {
  const actual = await importOriginal()
  return {
    ...actual,
    api: { me: vi.fn(), listRefuels: vi.fn(), createRefuel: vi.fn(), updateRefuel: vi.fn(), deleteRefuel: vi.fn() },
  }
})
vi.mock('../src/utils/image.js', () => ({ shrinkImage: vi.fn(async (file) => file) }))

const REFUEL = { id: 3, date: '2027-01-10', amount: '1234.50', liters: '34.10', paid_by: LUIS, ticket_photo_url: '/api/v1/refuels/3/ticket' }

beforeEach(() => {
  vi.clearAllMocks()
  resetAuthState()
  loginAsAna()
})

async function fill(wrapper, { date = '2027-01-10', amount = '52,30', liters = '34.10', payer = LUIS.id } = {}) {
  await wrapper.find('input[name="date"]').setValue(date)
  await wrapper.find('input[name="amount"]').setValue(amount)
  await wrapper.find('input[name="liters"]').setValue(liters)
  await wrapper.find(`input[name="paid_by"][value="${payer}"]`).setValue(true)
}

async function submit(wrapper) {
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

describe('RefuelForm (RF-7)', () => {
  it('ca_7_1: the ticket photo is optional', async () => {
    api.createRefuel.mockResolvedValue(ok({ id: 1 }, 201))
    const wrapper = mount(RefuelForm)
    await fill(wrapper)

    await submit(wrapper)

    expect(api.createRefuel).toHaveBeenCalledWith({ date: '2027-01-10', amount: '52.30', liters: '34.10', paid_by: LUIS.id })
    expect(wrapper.emitted('saved')).toHaveLength(1)
  })

  it('ca_7_1: sends the ticket photo when there is one', async () => {
    api.createRefuel.mockResolvedValue(ok({ id: 1 }, 201))
    const ticket = new File(['jpeg'], 'ticket.jpg', { type: 'image/jpeg' })
    const wrapper = mount(RefuelForm)
    await fill(wrapper)
    const input = wrapper.find('input[name="ticket_photo"]')
    Object.defineProperty(input.element, 'files', { value: [ticket] })
    await input.trigger('change')

    await submit(wrapper)

    expect(shrinkImage).toHaveBeenCalledWith(ticket)
    expect(api.createRefuel.mock.calls[0][0].ticket_photo).toBe(ticket)
  })

  it('ca_7_2: shows which fields are wrong without calling the API', async () => {
    const wrapper = mount(RefuelForm)
    await wrapper.find('input[name="date"]').setValue('')
    await wrapper.find('input[name="amount"]').setValue('0')

    await submit(wrapper)

    expect(api.createRefuel).not.toHaveBeenCalled()
    expect(wrapper.find('[data-error="date"]').text()).toBe('La fecha es obligatoria.')
    expect(wrapper.find('[data-error="amount"]').text()).toBe('El importe debe ser mayor que 0.')
    expect(wrapper.find('[data-error="liters"]').text()).toBe('Los litros son obligatorios.')
  })

  it('ca_7_2: shows the field errors of the backend', async () => {
    api.createRefuel.mockRejectedValue(
      new ApiError(400, 'VALIDATION_ERROR', 'Hay datos incorrectos. Revisa los campos marcados.', {
        paid_by: ['Esa persona no pertenece al coche.'],
      }),
    )
    const wrapper = mount(RefuelForm)
    await fill(wrapper)

    await submit(wrapper)

    expect(wrapper.find('[role="alert"]').text()).toBe('Hay datos incorrectos. Revisa los campos marcados.')
    expect(wrapper.find('[data-error="paidBy"]').text()).toBe('Esa persona no pertenece al coche.')
  })

  it('ca_7_3: edits an existing refuel', async () => {
    api.updateRefuel.mockResolvedValue(ok(REFUEL))
    const wrapper = mount(RefuelForm, { props: { refuel: REFUEL } })

    expect(wrapper.find('input[name="amount"]').element.value).toBe('1234,50')
    await wrapper.find('input[name="liters"]').setValue('30')
    await submit(wrapper)

    expect(api.updateRefuel).toHaveBeenCalledWith(3, { date: '2027-01-10', amount: '1234.50', liters: '30', paid_by: LUIS.id })
  })
})

describe('RefuelView (RF-7)', () => {
  async function mountView() {
    api.listRefuels.mockResolvedValue(ok([REFUEL]))
    const router = await routerAt('/refuels')
    const wrapper = mount(RefuelView, { global: { plugins: [router] } })
    await flushPromises()
    return wrapper
  }

  it('lists the refuels of the open period', async () => {
    const wrapper = await mountView()

    const item = wrapper.find('[data-test="refuel"]')
    expect(item.text()).toContain('10/01/2027')
    expect(item.text()).toContain('1.234,50 €')
    expect(item.text()).toContain('34,10 L')
    expect(item.text()).toContain('Pagó Luis')
    expect(item.find('a[href="/api/v1/refuels/3/ticket"]').exists()).toBe(true)
  })

  it('ca_7_3: deletes a refuel after confirming', async () => {
    api.deleteRefuel.mockResolvedValue(ok(null, 204))
    const wrapper = await mountView()
    api.listRefuels.mockResolvedValue(ok([]))

    await wrapper.find('button[data-action="delete"]').trigger('click')
    expect(api.deleteRefuel).not.toHaveBeenCalled()
    await wrapper.find('button[data-action="confirm-delete"]').trigger('click')
    await flushPromises()

    expect(api.deleteRefuel).toHaveBeenCalledWith(3)
    expect(wrapper.text()).toContain('Todavía no hay repostajes en este periodo.')
  })
})
