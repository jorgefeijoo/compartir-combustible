import { describe, it, expect, vi, beforeEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { api } from '../src/api/index.js'
import { resetAuthState } from '../src/composables/useAuth.js'
import { monthGrid, formatRange } from '../src/utils/dates.js'
import CalendarView from '../src/views/CalendarView.vue'
import DayView from '../src/views/DayView.vue'
import { ANA, LUIS, loginAsAna, ok, routerAt, shift } from './helpers.js'

vi.mock('../src/api/index.js', async (importOriginal) => {
  const actual = await importOriginal()
  return { ...actual, api: { listShifts: vi.fn(), listRequests: vi.fn(), me: vi.fn() } }
})

const DAY_SHIFTS = [
  shift({ id: 1, owner: ANA, start: '2027-01-10T08:00:00+01:00', end: '2027-01-10T10:00:00+01:00' }),
  shift({ id: 2, owner: LUIS, start: '2027-01-10T12:00:00+01:00', end: '2027-01-10T14:00:00+01:00', status: 'in_progress', pending: 9 }),
  shift({ id: 3, owner: ANA, start: '2027-01-10T16:00:00+01:00', end: '2027-01-10T18:00:00+01:00', status: 'completed', distance_km: 120 }),
]
const PENDING_CREATION = {
  id: 7,
  action: 'create',
  status: 'pending',
  shift_id: null,
  proposed_start: '2027-01-10T19:00:00+01:00',
  proposed_end: '2027-01-10T21:00:00+01:00',
  requested_by: ANA,
  target_owner: LUIS,
}

beforeEach(() => {
  vi.clearAllMocks()
  resetAuthState()
  loginAsAna()
  api.listShifts.mockResolvedValue(ok(DAY_SHIFTS))
  api.listRequests.mockResolvedValue(ok([PENDING_CREATION]))
})

async function mountView(component, path, props = {}) {
  const router = await routerAt(path)
  const wrapper = mount(component, { props, global: { plugins: [router] } })
  await flushPromises()
  return wrapper
}

describe('DayView (RF-1)', () => {
  it('ca_1_2: shows the shifts of the day ordered by start time', async () => {
    const wrapper = await mountView(DayView, '/day/2027-01-10', { date: '2027-01-10' })

    expect(api.listShifts).toHaveBeenCalledWith('2027-01-10', '2027-01-10')
    const times = wrapper.findAll('[data-test="shift"] .shift-time').map((node) => node.text())
    expect(times).toEqual(['08:00 – 10:00', '12:00 – 14:00', '16:00 – 18:00'])
  })

  it('ca_1_1: identifies the owner of each shift with its color', async () => {
    const wrapper = await mountView(DayView, '/day/2027-01-10', { date: '2027-01-10' })

    const cards = wrapper.findAll('[data-test="shift"]')
    expect(cards.map((card) => card.find('.shift-owner').text())).toEqual(['Ana', 'Luis', 'Ana'])
    expect(cards[0].classes()).toContain('person-0')
    expect(cards[1].classes()).toContain('person-1')
  })

  it('ca_1_1: distinguishes confirmed shifts from pending ones', async () => {
    const wrapper = await mountView(DayView, '/day/2027-01-10', { date: '2027-01-10' })

    const cards = wrapper.findAll('[data-test="shift"]')
    expect(cards[0].text()).toContain('Confirmado')
    expect(cards[1].text()).toContain('Cambio pendiente de aprobación')
    expect(cards[2].text()).toContain('Completado · 120 km')

    const pending = wrapper.findAll('[data-test="pending-shift"]')
    expect(pending).toHaveLength(1)
    expect(pending[0].text()).toContain('Luis')
    expect(pending[0].text()).toContain('19:00 – 21:00')
    expect(pending[0].text()).toContain('Pendiente de aprobación')
  })

  it('shows an empty state and offers to create a shift', async () => {
    api.listShifts.mockResolvedValue(ok([]))
    api.listRequests.mockResolvedValue(ok([]))

    const wrapper = await mountView(DayView, '/day/2027-01-10', { date: '2027-01-10' })

    expect(wrapper.text()).toContain('No hay turnos este día.')
    expect(wrapper.find('a[href="/shifts/new?date=2027-01-10"]').exists()).toBe(true)
  })
})

describe('CalendarView (RF-1)', () => {
  it('ca_1_1: marks each day with one dot per shift, colored by person, pending ones apart', async () => {
    const wrapper = await mountView(CalendarView, '/?month=2027-01')

    expect(api.listShifts).toHaveBeenCalledWith('2027-01-01', '2027-01-31')
    expect(wrapper.find('h1').text()).toBe('enero de 2027')
    const day = wrapper.find('[data-day="2027-01-10"]')
    expect(day.attributes('href')).toBe('/day/2027-01-10')
    expect(day.findAll('.dot.person-0')).toHaveLength(2)
    expect(day.findAll('.dot.person-1')).toHaveLength(2)
    expect(day.findAll('.dot.pending')).toHaveLength(1)
    expect(wrapper.find('[data-day="2027-01-11"]').findAll('.dot')).toHaveLength(0)
  })

  it('moves to the previous and next month', async () => {
    const wrapper = await mountView(CalendarView, '/?month=2027-01')

    expect(wrapper.find('a[data-test="prev-month"]').attributes('href')).toBe('/?month=2026-12')
    expect(wrapper.find('a[data-test="next-month"]').attributes('href')).toBe('/?month=2027-02')
  })
})

describe('date helpers', () => {
  it('builds a Monday-first month grid', () => {
    const weeks = monthGrid(2027, 1)
    expect(weeks[0].map((d) => d.key)).toEqual([
      '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-01', '2027-01-02', '2027-01-03',
    ])
    expect(weeks.flat().filter((d) => d.inMonth)).toHaveLength(31)
  })

  it('shows the dates when a shift crosses midnight', () => {
    expect(formatRange('2027-01-10T22:00:00+01:00', '2027-01-11T02:00:00+01:00')).toBe('10/01 22:00 – 11/01 02:00')
  })
})
