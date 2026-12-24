// Form validation: format only, to warn before sending. The backend validates
// everything again and owns every business rule (constitution, principle 3).
// Messages match the backend ones.

const DECIMAL = /^\d+([.,]\d+)?$/
const INTEGER = /^-?\d+$/

const isBlank = (value) => value === undefined || value === null || String(value).trim() === ''

export function isValid(errors) {
  return Object.keys(errors).length === 0
}

/** "52,30" -> "52.30": the API always expects a dot. */
export function normalizeDecimal(value) {
  return String(value).trim().replace(',', '.')
}

function positiveDecimalError(value, { name, article, plural = false }) {
  const verb = plural ? 'son' : 'es'
  const required = plural ? 'obligatorios' : 'obligatorio'
  const must = plural ? 'deben' : 'debe'
  const bigger = plural ? 'mayores' : 'mayor'
  if (isBlank(value)) return `${article} ${name} ${verb} ${required}.`
  const text = String(value).trim()
  if (!DECIMAL.test(text)) return `${article} ${name} ${must} ser un número.`
  const decimals = text.split(/[.,]/)[1] ?? ''
  if (decimals.length > 2) return 'Usa como máximo 2 decimales.'
  if (Number(normalizeDecimal(text)) <= 0) return `${article} ${name} ${must} ser ${bigger} que 0.`
  return null
}

/** RF-2 / RF-3: start and end of a shift (datetime-local values). */
export function validateShiftForm({ start, end }) {
  const errors = {}
  if (isBlank(start)) errors.start = 'Indica la hora de inicio.'
  if (isBlank(end)) errors.end = 'Indica la hora de fin.'
  if (isValid(errors) && new Date(end) <= new Date(start)) {
    errors.end = 'La hora de fin debe ser posterior a la de inicio'
  }
  return errors
}

/** RF-5 / RF-6: odometer km and its photo, both mandatory. */
export function validateOdometerForm({ km, photo }) {
  const errors = {}
  if (isBlank(km)) errors.km = 'Los km son obligatorios.'
  else if (!INTEGER.test(String(km).trim())) errors.km = 'Los km deben ser un número entero.'
  else if (Number(km) < 0) errors.km = 'Los km no pueden ser negativos.'
  if (!photo) errors.photo = 'La foto es obligatoria.'
  return errors
}

/** RF-7: date, amount, liters and payer are mandatory; the ticket photo is optional. */
export function validateRefuelForm({ date, amount, liters, paidBy }) {
  const errors = {}
  if (isBlank(date)) errors.date = 'La fecha es obligatoria.'
  const amountError = positiveDecimalError(amount, { name: 'importe', article: 'El' })
  if (amountError) errors.amount = amountError
  const litersError = positiveDecimalError(liters, { name: 'litros', article: 'Los', plural: true })
  if (litersError) errors.liters = litersError
  if (isBlank(paidBy)) errors.paidBy = 'Indica quién ha pagado.'
  return errors
}
