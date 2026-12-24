import { describe, it, expect, vi, beforeEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { api, ApiError } from '../src/api/index.js'
import { resetAuthState } from '../src/composables/useAuth.js'
import SummaryView from '../src/views/SummaryView.vue'
import { ANA, LUIS, loginAsAna, ok, routerAt } from './helpers.js'

vi.mock('../src/api/index.js', async (importOriginal) => {
  const actual = await importOriginal()
  return { ...actual, api: { me: vi.fn(), getSummary: vi.fn(), settle: vi.fn() } }
})

const SUMMARY = {
  period_start: null,
  members: [ANA, LUIS],
  total_amount: '52.30',
  total_liters: '34.10',
  total_km: 550,
  consumption_l_100km: '6.2',
  km_by_user: { 1: 320, 2: 230 },
  paid_by_user: { 1: '0.00', 2: '52.30' },
  share_by_user: { 1: '30.43', 2: '21.87' },
  balance: { debtor: 1, creditor: 2, amount: '30.43', text: 'Ana debe 30,43 € a Luis' },
}
const EMPTY = {
  ...SUMMARY,
  period_start: '2027-01-31T20:00:00+01:00',
  total_amount: '0.00',
  total_km: 0,
  consumption_l_100km: null,
  km_by_user: { 1: 0, 2: 0 },
  paid_by_user: { 1: '0.00', 2: '0.00' },
  share_by_user: { 1: '0.00', 2: '0.00' },
  balance: { debtor: null, creditor: null, amount: '0.00', text: 'No hay deudas pendientes.' },
}

beforeEach(() => {
  vi.clearAllMocks()
  resetAuthState()
  loginAsAna()
  api.getSummary.mockResolvedValue(ok(SUMMARY))
})

async function mountView() {
  const router = await routerAt('/summary')
  const wrapper = mount(SummaryView, { global: { plugins: [router] }, attachTo: document.body })
  await flushPromises()
  return wrapper
}

describe('SummaryView', () => {
  it('ca_8_1: shows the average consumption', async () => {
    const wrapper = await mountView()

    expect(wrapper.find('[data-test="consumption"]').text()).toBe('6,2 L/100 km')
    wrapper.unmount()
  })

  it('ca_8_2: without km it says there is not enough data', async () => {
    api.getSummary.mockResolvedValue(ok(EMPTY))
    const wrapper = await mountView()

    expect(wrapper.find('[data-test="consumption"]').text()).toBe('Sin datos suficientes')
    expect(wrapper.text()).toContain('Desde el 31/01/2027')
    wrapper.unmount()
  })

  it('ca_9_1: shows km, paid and share of each person and the balance', async () => {
    const wrapper = await mountView()

    const rows = wrapper.findAll('[data-test="member-row"]').map((row) => row.findAll('th, td').map((cell) => cell.text()))
    expect(rows).toEqual([
      ['Ana', '320 km', '0,00 €', '30,43 €'],
      ['Luis', '230 km', '52,30 €', '21,87 €'],
    ])
    expect(wrapper.find('[data-test="balance"]').text()).toContain('Ana debe 30,43 € a Luis')
    expect(wrapper.text()).toContain('Desde el inicio')
    wrapper.unmount()
  })

  it('ca_10_1: asks for confirmation showing the balance before settling', async () => {
    const wrapper = await mountView()

    await wrapper.find('button[data-action="settle"]').trigger('click')

    const dialog = wrapper.find('[role="dialog"]')
    expect(dialog.exists()).toBe(true)
    expect(dialog.text()).toContain('Ana debe 30,43 € a Luis')
    expect(api.settle).not.toHaveBeenCalled()
    wrapper.unmount()
  })

  it('ca_10_1: cancelling closes the dialog without settling', async () => {
    const wrapper = await mountView()
    await wrapper.find('button[data-action="settle"]').trigger('click')

    await wrapper.find('[role="dialog"] button[data-action="cancel"]').trigger('click')

    expect(wrapper.find('[role="dialog"]').exists()).toBe(false)
    expect(api.settle).not.toHaveBeenCalled()
    wrapper.unmount()
  })

  it('ca_10_2: confirming sends the balance that was shown and starts a new period', async () => {
    api.settle.mockResolvedValue(ok({ id: 1 }, 201))
    const wrapper = await mountView()
    api.getSummary.mockResolvedValue(ok(EMPTY))

    await wrapper.find('button[data-action="settle"]').trigger('click')
    await wrapper.find('[role="dialog"] button[data-action="confirm"]').trigger('click')
    await flushPromises()

    expect(api.settle).toHaveBeenCalledWith({ debtor: 1, creditor: 2, amount: '30.43' })
    expect(wrapper.find('[role="dialog"]').exists()).toBe(false)
    expect(wrapper.find('[role="status"]').text()).toBe('Cuentas saldadas. Empieza un periodo nuevo.')
    expect(wrapper.find('[data-test="balance"]').text()).toContain('No hay deudas pendientes.')
    wrapper.unmount()
  })

  it('ca_10_1: if the balance changed meanwhile it reloads the summary', async () => {
    api.settle.mockRejectedValue(
      new ApiError(409, 'BALANCE_CHANGED', 'El saldo ha cambiado desde que lo consultaste. Revísalo antes de saldar.'),
    )
    const wrapper = await mountView()
    api.getSummary.mockResolvedValue(ok({ ...SUMMARY, balance: { ...SUMMARY.balance, amount: '33.00', text: 'Ana debe 33,00 € a Luis' } }))

    await wrapper.find('button[data-action="settle"]').trigger('click')
    await wrapper.find('[role="dialog"] button[data-action="confirm"]').trigger('click')
    await flushPromises()

    expect(api.getSummary).toHaveBeenCalledTimes(2)
    expect(wrapper.find('[role="alert"]').text()).toBe('El saldo ha cambiado desde que lo consultaste. Revísalo antes de saldar.')
    expect(wrapper.find('[data-test="balance"]').text()).toContain('Ana debe 33,00 € a Luis')
    wrapper.unmount()
  })
})
