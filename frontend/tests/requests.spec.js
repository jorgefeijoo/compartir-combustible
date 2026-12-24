import { describe, it, expect, vi, beforeEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { api } from '../src/api/index.js'
import { resetAuthState } from '../src/composables/useAuth.js'
import { resetPendingRequests } from '../src/composables/usePendingRequests.js'
import PendingRequestsBadge from '../src/components/PendingRequestsBadge.vue'
import RequestsView from '../src/views/RequestsView.vue'
import { ANA, LUIS, loginAsAna, ok, routerAt } from './helpers.js'

vi.mock('../src/api/index.js', async (importOriginal) => {
  const actual = await importOriginal()
  return {
    ...actual,
    api: {
      me: vi.fn(),
      listRequests: vi.fn(),
      approveRequest: vi.fn(),
      rejectRequest: vi.fn(),
      withdrawRequest: vi.fn(),
    },
  }
})

const FOR_ME = [
  {
    id: 11,
    action: 'update',
    status: 'pending',
    requested_by: LUIS,
    target_owner: ANA,
    current_start: '2027-01-10T08:00:00+01:00',
    current_end: '2027-01-10T14:00:00+01:00',
    proposed_start: '2027-01-10T09:00:00+01:00',
    proposed_end: '2027-01-10T15:00:00+01:00',
  },
  {
    id: 12,
    action: 'delete',
    status: 'pending',
    requested_by: LUIS,
    target_owner: ANA,
    current_start: '2027-01-12T08:00:00+01:00',
    current_end: '2027-01-12T10:00:00+01:00',
    proposed_start: null,
    proposed_end: null,
  },
]
const BY_ME = [
  {
    id: 21,
    action: 'create',
    status: 'pending',
    requested_by: ANA,
    target_owner: LUIS,
    current_start: null,
    current_end: null,
    proposed_start: '2027-01-11T18:00:00+01:00',
    proposed_end: '2027-01-11T20:00:00+01:00',
  },
]

function mockLists(forMe = FOR_ME, byMe = BY_ME) {
  api.listRequests.mockImplementation(async (query) => ok(query.for === 'me' ? forMe : byMe))
}

beforeEach(() => {
  vi.clearAllMocks()
  resetAuthState()
  resetPendingRequests()
  loginAsAna()
  mockLists()
})

async function mountWithRouter(component) {
  const router = await routerAt('/requests')
  const wrapper = mount(component, { global: { plugins: [router] }, attachTo: document.body })
  await flushPromises()
  return wrapper
}

describe('PendingRequestsBadge (RF-4)', () => {
  it('ca_4_1: shows how many changes are waiting for my approval', async () => {
    const wrapper = await mountWithRouter(PendingRequestsBadge)

    expect(api.listRequests).toHaveBeenCalledWith({ status: 'pending', for: 'me' })
    expect(wrapper.find('.badge-count').text()).toBe('2')
    expect(wrapper.attributes('aria-label')).toBe('2 cambios pendientes de tu aprobación')
    expect(wrapper.attributes('href')).toBe('/requests')
    wrapper.unmount()
  })

  it('checks again when the app gets the focus back', async () => {
    const wrapper = await mountWithRouter(PendingRequestsBadge)
    mockLists([FOR_ME[0]], [])

    window.dispatchEvent(new Event('focus'))
    await flushPromises()

    expect(wrapper.find('.badge-count').text()).toBe('1')
    wrapper.unmount()
  })
})

describe('RequestsView (RF-4)', () => {
  it('ca_4_1: lists the changes to approve and my own proposals', async () => {
    const wrapper = await mountWithRouter(RequestsView)

    const toApprove = wrapper.findAll('[data-test="request-for-me"]')
    expect(toApprove).toHaveLength(2)
    expect(toApprove[0].text()).toContain('Luis propone cambiar tu turno (10/01/2027, 08:00 – 14:00) a 10/01/2027, 09:00 – 15:00')
    expect(toApprove[1].text()).toContain('Luis propone eliminar tu turno (12/01/2027, 08:00 – 10:00)')
    const mine = wrapper.findAll('[data-test="request-by-me"]')
    expect(mine[0].text()).toContain('Propones un turno para Luis: 11/01/2027, 18:00 – 20:00')
    wrapper.unmount()
  })

  it('ca_4_3: approving applies the change and refreshes the list', async () => {
    api.approveRequest.mockResolvedValue(ok({ ...FOR_ME[0], status: 'approved' }))
    const wrapper = await mountWithRouter(RequestsView)
    mockLists([FOR_ME[1]], BY_ME)

    await wrapper.find('[data-test="request-for-me"] button[data-action="approve"]').trigger('click')
    await flushPromises()

    expect(api.approveRequest).toHaveBeenCalledWith(11)
    expect(wrapper.find('[role="status"]').text()).toBe('Cambio aprobado.')
    expect(wrapper.findAll('[data-test="request-for-me"]')).toHaveLength(1)
    wrapper.unmount()
  })

  it('ca_4_3: an automatic rejection explains why', async () => {
    api.approveRequest.mockResolvedValue(
      ok({ ...FOR_ME[0], status: 'auto_rejected', reason: 'Se solapa con el turno de Luis el 10/01/2027 de 14:00 a 16:00.' }),
    )
    const wrapper = await mountWithRouter(RequestsView)

    await wrapper.find('button[data-action="approve"]').trigger('click')
    await flushPromises()

    expect(wrapper.find('[role="status"]').text()).toBe(
      'No se ha podido aplicar: Se solapa con el turno de Luis el 10/01/2027 de 14:00 a 16:00.',
    )
    wrapper.unmount()
  })

  it('ca_4_4: rejecting discards the change', async () => {
    api.rejectRequest.mockResolvedValue(ok({ ...FOR_ME[0], status: 'rejected' }))
    const wrapper = await mountWithRouter(RequestsView)

    await wrapper.find('button[data-action="reject"]').trigger('click')
    await flushPromises()

    expect(api.rejectRequest).toHaveBeenCalledWith(11)
    expect(wrapper.find('[role="status"]').text()).toBe('Cambio rechazado.')
    wrapper.unmount()
  })

  it('ca_4_5: the author can withdraw a proposal', async () => {
    api.withdrawRequest.mockResolvedValue(ok({ ...BY_ME[0], status: 'withdrawn' }))
    const wrapper = await mountWithRouter(RequestsView)

    await wrapper.find('[data-test="request-by-me"] button[data-action="withdraw"]').trigger('click')
    await flushPromises()

    expect(api.withdrawRequest).toHaveBeenCalledWith(21)
    expect(wrapper.find('[role="status"]').text()).toBe('Propuesta retirada.')
    wrapper.unmount()
  })

  it('shows an empty state', async () => {
    mockLists([], [])
    const wrapper = await mountWithRouter(RequestsView)

    expect(wrapper.text()).toContain('No tienes cambios pendientes de aprobar.')
    wrapper.unmount()
  })
})
