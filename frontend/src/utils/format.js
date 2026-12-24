// Presentation of numbers and dates in Spanish ("1.234,50 €"). No calculations here.

function groupThousands(digits) {
  return digits.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
}

export function formatNumber(value, decimals = 2) {
  const [integer, fraction] = Number(value).toFixed(decimals).split('.')
  const sign = integer.startsWith('-') ? '-' : ''
  const grouped = groupThousands(sign ? integer.slice(1) : integer)
  return `${sign}${grouped}${fraction ? `,${fraction}` : ''}`
}

export const formatEuros = (value) => `${formatNumber(value, 2)} €`
export const formatLiters = (value) => `${formatNumber(value, 2)} L`
export const formatKm = (value) => `${formatNumber(value, 0)} km`

/** "2027-01-10" -> "10/01/2027" */
export function formatDate(isoDate) {
  const [year, month, day] = isoDate.slice(0, 10).split('-')
  return `${day}/${month}/${year}`
}

/** "1234.50" -> "1234,50": value for an editable decimal input. */
export function toDecimalInput(value) {
  return String(value ?? '').replace('.', ',')
}
