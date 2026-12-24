import { describe, it, expect, vi, beforeEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { api } from '../src/api/index.js'
import { resetAuthState } from '../src/composables/useAuth.js'
import HistoryView from '../src/views/HistoryView.vue'
import { ANA, LUIS, loginAsAna, ok, routerAt } from './helpers.js'

vi.mock('../src/api/index.js', async (importOriginal) => {
  const actual = await importOriginal()
  return { ...actual, api: { me: vi.fn(), listSettlements: vi.fn() } }
})

const SECOND = {
  id: 2,
  closed_at: '2027-02-28T21:15:00+01:00',
  closed_by: LUIS,
  period_start: '2027-01-31T20:00:00+01:00',
  period_end: '2027-02-28T21:15:00+01:00',
  members: [ANA, LUIS],
  total_amount: '120.00',
  total_liters: '80.00',
  total_km: 1000,
  consumption_l_100km: '8.0',
  km_by_user: { 1: 600, 2: 400 },
  paid_by_user: { 1: '120.00', 2: '0.00' },
  share_by_user: { 1: '72.00', 2: '48.00' },
  balance: { debtor: 2, creditor: 1, amount: '48.00', text: 'Luis debe 48,00 € a Ana' },
}
const FIRST = {
  ...SECOND,
  id: 1,
  closed_at: '2027-01-31T20:00:00+01:00',
  closed_by: ANA,
  period_start: null,
  period_end: '2027-01-31T20:00:00+01:00',
  total_amount: '52.30',
  total_liters: '34.10',
  total_km: 550,
  consumption_l_100km: '6.2',
  km_by_user: { 1: 320, 2: 230 },
  paid_by_user: { 1: '0.00', 2: '52.30' },
  share_by_user: { 1: '30.43', 2: '21.87' },
  balance: { debtor: 1, creditor: 2, amount: '30.43', text: 'Ana debe 30,43 € a Luis' },
}

beforeEach(() => {
  vi.clearAllMocks()
  resetAuthState()
  loginAsAna()
})

async function mountView(settlements = [SECOND, FIRST]) {
  api.listSettlements.mockResolvedValue(ok(settlements))
  const router = await routerAt('/history')
  const wrapper = mount(HistoryView, { global: { plugins: [router] } })
  await flushPromises()
  return wrapper
}

describe('HistoryView (RF-10)', () => {
  it('ca_10_2: lists the settled periods, newest first, with dates, spending, km and balance', async () => {
    const wrapper = await mountView()

    const items = wrapper.findAll('[data-test="settlement"]')
    expect(items).toHaveLength(2)
    expect(items[0].find('h2').text()).toBe('Del 31/01/2027 al 28/02/2027')
    expect(items[0].text()).toContain('120,00 €')
    expect(items[0].text()).toContain('Ana 600 km · Luis 400 km')
    expect(items[0].text()).toContain('Luis debe 48,00 € a Ana')
    expect(items[0].text()).toContain('Saldado por Luis')
    expect(items[1].find('h2').text()).toBe('Desde el inicio hasta el 31/01/2027')
    expect(items[1].text()).toContain('Ana debe 30,43 € a Luis')
  })

  it('ca_10_2: shows the detail of a period on demand', async () => {
    const wrapper = await mountView()
    const first = wrapper.findAll('[data-test="settlement"]')[1]
    expect(first.find('[data-test="member-row"]').exists()).toBe(false)

    const toggle = first.find('button[data-action="toggle"]')
    expect(toggle.attributes('aria-expanded')).toBe('false')
    await toggle.trigger('click')

    expect(toggle.attributes('aria-expanded')).toBe('true')
    const rows = first.findAll('[data-test="member-row"]').map((row) => row.findAll('th, td').map((cell) => cell.text()))
    expect(rows).toEqual([
      ['Ana', '320 km', '0,00 €', '30,43 €'],
      ['Luis', '230 km', '52,30 €', '21,87 €'],
    ])
    expect(first.find('[data-test="consumption"]').text()).toBe('6,2 L/100 km')
  })

  it('shows an empty state', async () => {
    const wrapper = await mountView([])

    expect(wrapper.text()).toContain('Todavía no se han saldado cuentas.')
  })
})
