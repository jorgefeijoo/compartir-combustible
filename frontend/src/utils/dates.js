// Date helpers for presentation only (calendar layout and labels, in local time).

const pad = (value) => String(value).padStart(2, '0')
const timeFormat = new Intl.DateTimeFormat('es-ES', { hour: '2-digit', minute: '2-digit', hour12: false })
const dayTitleFormat = new Intl.DateTimeFormat('es-ES', { weekday: 'long', day: 'numeric', month: 'long' })
const monthFormat = new Intl.DateTimeFormat('es-ES', { month: 'long', year: 'numeric' })
const dateTimeFormat = new Intl.DateTimeFormat('es-ES', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
})

/** Local date -> "2027-01-10". */
export function dateKey(date) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function parseDateKey(key) {
  const [year, month, day] = key.split('-').map(Number)
  return new Date(year, month - 1, day)
}

export function todayKey() {
  return dateKey(new Date())
}

export function monthKey({ year, month }) {
  return `${year}-${pad(month)}`
}

/** "2027-01" -> { year: 2027, month: 1 }; anything else -> the current month. */
export function parseMonthKey(value) {
  const match = /^(\d{4})-(\d{2})$/.exec(value ?? '')
  if (match && Number(match[2]) >= 1 && Number(match[2]) <= 12) {
    return { year: Number(match[1]), month: Number(match[2]) }
  }
  const now = new Date()
  return { year: now.getFullYear(), month: now.getMonth() + 1 }
}

export function addMonths({ year, month }, delta) {
  const date = new Date(year, month - 1 + delta, 1)
  return { year: date.getFullYear(), month: date.getMonth() + 1 }
}

export function monthBounds({ year, month }) {
  return { first: dateKey(new Date(year, month - 1, 1)), last: dateKey(new Date(year, month, 0)) }
}

/** Weeks (Monday first) covering the whole month: [[{ key, day, inMonth }, ...7], ...]. */
export function monthGrid(year, month) {
  const offset = (new Date(year, month - 1, 1).getDay() + 6) % 7
  const daysInMonth = new Date(year, month, 0).getDate()
  const cells = Math.ceil((offset + daysInMonth) / 7) * 7
  const weeks = []
  for (let index = 0; index < cells; index += 1) {
    const date = new Date(year, month - 1, 1 - offset + index)
    if (index % 7 === 0) weeks.push([])
    weeks.at(-1).push({ key: dateKey(date), day: date.getDate(), inMonth: date.getMonth() === month - 1 })
  }
  return weeks
}

/** Does [start, end) share time with the local day `key`? */
export function touchesDay(startIso, endIso, key) {
  const dayStart = parseDateKey(key)
  const dayEnd = new Date(dayStart.getFullYear(), dayStart.getMonth(), dayStart.getDate() + 1)
  return new Date(startIso) < dayEnd && new Date(endIso) > dayStart
}

export function formatTime(iso) {
  return timeFormat.format(new Date(iso))
}

export function formatDateTime(iso) {
  return dateTimeFormat.format(new Date(iso)).replace(',', '')
}

/** "08:00 – 14:00", or with dates when it crosses midnight: "10/01 22:00 – 11/01 02:00". */
export function formatRange(startIso, endIso) {
  const start = new Date(startIso)
  const end = new Date(endIso)
  if (dateKey(start) === dateKey(end)) return `${formatTime(start)} – ${formatTime(end)}`
  const day = (date) => `${pad(date.getDate())}/${pad(date.getMonth() + 1)}`
  return `${day(start)} ${formatTime(start)} – ${day(end)} ${formatTime(end)}`
}

/** "Domingo, 10 de enero" */
export function formatDayTitle(key) {
  const text = dayTitleFormat.format(parseDateKey(key))
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** "enero de 2027" */
export function formatMonth({ year, month }) {
  return monthFormat.format(new Date(year, month - 1, 1))
}

/** ISO datetime -> value for <input type="datetime-local"> in local time: "2027-01-10T08:00". */
export function toLocalInput(iso) {
  const date = new Date(iso)
  return `${dateKey(date)}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

/** "10/01/2027, 08:00 – 14:00", or "10/01 22:00 – 11/01 02:00" when it crosses midnight. */
export function formatSlot(startIso, endIso) {
  const start = new Date(startIso)
  if (dateKey(start) !== dateKey(new Date(endIso))) return formatRange(startIso, endIso)
  return `${pad(start.getDate())}/${pad(start.getMonth() + 1)}/${start.getFullYear()}, ${formatRange(startIso, endIso)}`
}

/** ISO datetime -> "31/01/2027" (local date). */
export function formatLocalDate(iso) {
  const date = new Date(iso)
  return `${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()}`
}
