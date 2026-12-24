import { describe, it, expect, vi, beforeEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory } from 'vue-router'
import { api, ApiError } from '../src/api/index.js'
import { createAppRouter } from '../src/router.js'
import { resetAuthState, useAuth } from '../src/composables/useAuth.js'
import LoginView from '../src/views/LoginView.vue'

vi.mock('../src/api/index.js', async (importOriginal) => {
  const actual = await importOriginal()
  return { ...actual, api: { me: vi.fn(), login: vi.fn(), logout: vi.fn() } }
})

const ANA = { id: 1, username: 'ana', name: 'Ana', members: [{ id: 1, name: 'Ana' }, { id: 2, name: 'Luis' }] }

beforeEach(() => {
  vi.clearAllMocks()
  resetAuthState()
})

async function routerAt(path) {
  const router = createAppRouter(createMemoryHistory())
  router.push(path)
  await router.isReady()
  return router
}

describe('route guard (RF-11)', () => {
  it('ca_11_1: redirects to the login without a session', async () => {
    api.me.mockRejectedValue(new ApiError(401, 'NOT_AUTHENTICATED', 'Tienes que iniciar sesión.'))

    const router = await routerAt('/')

    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query.next).toBe('/')
  })

  it('ca_11_1: lets a member with a session in', async () => {
    api.me.mockResolvedValue({ status: 200, data: ANA })

    const router = await routerAt('/')

    expect(router.currentRoute.value.name).toBe('calendar')
    expect(useAuth().user.value.name).toBe('Ana')
    expect(useAuth().partner.value).toEqual({ id: 2, name: 'Luis' })
  })

  it('ca_11_2: a user outside the car is sent to the login', async () => {
    api.me.mockRejectedValue(new ApiError(403, 'NOT_CAR_MEMBER', 'Tu usuario no tiene acceso a este coche.'))

    const router = await routerAt('/refuels')

    expect(router.currentRoute.value.name).toBe('login')
  })
})

describe('LoginView', () => {
  async function mountLogin(next = '/refuels') {
    api.me.mockRejectedValue(new ApiError(401, 'NOT_AUTHENTICATED', 'Tienes que iniciar sesión.'))
    const router = await routerAt(`/login?next=${encodeURIComponent(next)}`)
    const wrapper = mount(LoginView, { global: { plugins: [router] } })
    return { router, wrapper }
  }

  it('ca_11_1: shows the error message of the backend', async () => {
    api.login.mockRejectedValue(new ApiError(400, 'INVALID_CREDENTIALS', 'Usuario o contraseña incorrectos.'))
    const { wrapper } = await mountLogin()

    await wrapper.find('input[name="username"]').setValue('ana')
    await wrapper.find('input[name="password"]').setValue('mala')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(api.login).toHaveBeenCalledWith('ana', 'mala')
    expect(wrapper.find('[role="alert"]').text()).toBe('Usuario o contraseña incorrectos.')
  })

  it('asks for both fields before calling the API', async () => {
    const { wrapper } = await mountLogin()

    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(api.login).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Escribe tu usuario y tu contraseña.')
  })

  it('ca_11_1: goes to the requested page after a successful login', async () => {
    api.login.mockResolvedValue({ status: 200, data: ANA })
    const { router, wrapper } = await mountLogin('/refuels')

    await wrapper.find('input[name="username"]').setValue('ana')
    await wrapper.find('input[name="password"]').setValue('buena')
    await wrapper.find('form').trigger('submit')

    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/refuels'))
    expect(useAuth().user.value.id).toBe(1)
  })
})
