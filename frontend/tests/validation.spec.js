import { describe, it, expect } from 'vitest'
import {
  isValid,
  normalizeDecimal,
  validateOdometerForm,
  validateRefuelForm,
  validateShiftForm,
} from '../src/utils/validation.js'

const photo = new File(['jpeg'], 'km.jpg', { type: 'image/jpeg' })

describe('shift form (RF-2)', () => {
  it('accepts a valid range', () => {
    expect(validateShiftForm({ start: '2027-01-10T08:00', end: '2027-01-10T14:00' })).toEqual({})
  })

  it('requires start and end', () => {
    expect(validateShiftForm({ start: '', end: '' })).toEqual({
      start: 'Indica la hora de inicio.',
      end: 'Indica la hora de fin.',
    })
  })

  it.each([
    ['2027-01-10T08:00', '2027-01-10T07:59'],
    ['2027-01-10T08:00', '2027-01-10T08:00'],
  ])('ca_2_2: rejects an end that is not after the start (%s → %s)', (start, end) => {
    expect(validateShiftForm({ start, end })).toEqual({ end: 'La hora de fin debe ser posterior a la de inicio' })
  })

  it('accepts a shift that crosses midnight', () => {
    expect(validateShiftForm({ start: '2027-01-10T22:00', end: '2027-01-11T02:00' })).toEqual({})
  })
})

describe('odometer form (RF-5, RF-6)', () => {
  it('accepts km and photo', () => {
    expect(validateOdometerForm({ km: '81230', photo })).toEqual({})
    expect(validateOdometerForm({ km: 0, photo })).toEqual({})
  })

  it('ca_5_1: requires km and photo', () => {
    expect(validateOdometerForm({ km: '', photo: null })).toEqual({
      km: 'Los km son obligatorios.',
      photo: 'La foto es obligatoria.',
    })
  })

  it.each([
    ['81230.5', 'Los km deben ser un número entero.'],
    ['abc', 'Los km deben ser un número entero.'],
    ['-3', 'Los km no pueden ser negativos.'],
  ])('rejects invalid km %s', (km, message) => {
    expect(validateOdometerForm({ km, photo })).toEqual({ km: message })
  })
})

describe('refuel form (RF-7)', () => {
  const valid = { date: '2027-01-10', amount: '52,30', liters: '34.10', paidBy: 1 }

  it('accepts a valid refuel, with comma or dot decimals', () => {
    expect(validateRefuelForm(valid)).toEqual({})
  })

  it('ca_7_2: reports every missing field', () => {
    expect(validateRefuelForm({ date: '', amount: '', liters: '', paidBy: null })).toEqual({
      date: 'La fecha es obligatoria.',
      amount: 'El importe es obligatorio.',
      liters: 'Los litros son obligatorios.',
      paidBy: 'Indica quién ha pagado.',
    })
  })

  it.each([
    ['amount', '0', 'El importe debe ser mayor que 0.'],
    ['amount', 'abc', 'El importe debe ser un número.'],
    ['amount', '10,123', 'Usa como máximo 2 decimales.'],
    ['liters', '0,00', 'Los litros deben ser mayores que 0.'],
    ['liters', '-2', 'Los litros deben ser un número.'],
  ])('ca_7_2: rejects %s = %s', (field, value, message) => {
    expect(validateRefuelForm({ ...valid, [field]: value })).toEqual({ [field]: message })
  })
})

describe('helpers', () => {
  it('normalizes decimals for the API', () => {
    expect(normalizeDecimal('52,30')).toBe('52.30')
    expect(normalizeDecimal(' 7.5 ')).toBe('7.5')
  })

  it('tells whether a form has no errors', () => {
    expect(isValid({})).toBe(true)
    expect(isValid({ km: 'x' })).toBe(false)
  })
})
