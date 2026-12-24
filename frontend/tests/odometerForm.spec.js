import { describe, it, expect, vi, beforeEach } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { api, ApiError } from '../src/api/index.js'
import { shrinkImage } from '../src/utils/image.js'
import OdometerForm from '../src/components/OdometerForm.vue'
import { ok, shift } from './helpers.js'

vi.mock('../src/api/index.js', async (importOriginal) => {
  const actual = await importOriginal()
  return { ...actual, api: { registerDeparture: vi.fn(), registerReturn: vi.fn() } }
})
vi.mock('../src/utils/image.js', () => ({ shrinkImage: vi.fn() }))

const photo = new File(['jpeg-bytes'], 'cuentakilometros.jpg', { type: 'image/jpeg' })
const smaller = new File(['small'], 'cuentakilometros.jpg', { type: 'image/jpeg' })

beforeEach(() => {
  vi.clearAllMocks()
  shrinkImage.mockResolvedValue(smaller)
})

function mountForm(mode = 'departure') {
  return mount(OdometerForm, { props: { shiftId: 5, mode } })
}

async function choosePhoto(wrapper, file = photo) {
  const input = wrapper.find('input[name="photo"]')
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true })
  await input.trigger('change')
}

async function submit(wrapper) {
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

describe('OdometerForm', () => {
  it('ca_5_1: does not send anything without the photo', async () => {
    const wrapper = mountForm()
    await wrapper.find('input[name="km"]').setValue('81230')

    await submit(wrapper)

    expect(api.registerDeparture).not.toHaveBeenCalled()
    expect(wrapper.find('[data-error="photo"]').text()).toBe('La foto es obligatoria.')
  })

  it('ca_5_1: does not send anything without valid km', async () => {
    const wrapper = mountForm()
    await wrapper.find('input[name="km"]').setValue('81230,5')
    await choosePhoto(wrapper)

    await submit(wrapper)

    expect(api.registerDeparture).not.toHaveBeenCalled()
    expect(wrapper.find('[data-error="km"]').text()).toBe('Los km deben ser un número entero.')
  })

  it('ca_5_1: sends the km and the reduced photo', async () => {
    const saved = { ...shift({ id: 5, start: '2027-01-10T08:00:00+01:00', end: '2027-01-10T14:00:00+01:00', status: 'in_progress' }), warnings: [] }
    api.registerDeparture.mockResolvedValue(ok(saved))
    const wrapper = mountForm()
    await wrapper.find('input[name="km"]').setValue('81230')
    await choosePhoto(wrapper)

    await submit(wrapper)

    expect(shrinkImage).toHaveBeenCalledWith(photo)
    expect(api.registerDeparture).toHaveBeenCalledWith(5, 81230, smaller)
    expect(wrapper.emitted('saved')[0]).toEqual([saved])
  })

  it('ca_5_2: shows the km gap warning without blocking the save', async () => {
    const warning = {
      code: 'KM_GAP',
      message: 'Los km de salida (81.250) no coinciden con los de la última vuelta registrada (81.230): diferencia de 20 km.',
    }
    api.registerDeparture.mockResolvedValue(ok({ id: 5, status: 'in_progress', warnings: [warning] }))
    const wrapper = mountForm()
    await wrapper.find('input[name="km"]').setValue('81250')
    await choosePhoto(wrapper)

    await submit(wrapper)

    expect(wrapper.find('[role="status"]').text()).toBe(warning.message)
    expect(wrapper.emitted('saved')).toHaveLength(1)
  })

  it('ca_6_2: shows the error when the return km are below the departure', async () => {
    api.registerReturn.mockRejectedValue(
      new ApiError(400, 'KM_BELOW_START', 'Los km de vuelta no pueden ser menores que los de salida', {
        km: ['Los km de vuelta no pueden ser menores que los de salida'],
      }),
    )
    const wrapper = mountForm('return')
    await wrapper.find('input[name="km"]').setValue('80000')
    await choosePhoto(wrapper)

    await submit(wrapper)

    expect(api.registerReturn).toHaveBeenCalledWith(5, 80000, smaller)
    expect(wrapper.find('[role="alert"]').text()).toBe('Los km de vuelta no pueden ser menores que los de salida')
    expect(wrapper.emitted('saved')).toBeUndefined()
  })

  it('labels the button by the reading being registered', () => {
    expect(mountForm('departure').find('button[type="submit"]').text()).toBe('Registrar salida')
    expect(mountForm('return').find('button[type="submit"]').text()).toBe('Registrar vuelta')
  })
})
