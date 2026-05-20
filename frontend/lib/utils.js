import clsx from 'clsx'

export function cn(...values) {
  return clsx(values)
}

export function todayIso() {
  return new Date().toISOString().slice(0, 10)
}

export function nowTime() {
  return new Date().toTimeString().slice(0, 5)
}

export function toKg(value, unit) {
  const number = Number(value || 0)
  return unit === 'lb' ? Number((number * 0.453592).toFixed(1)) : number
}

export function toCm(value, unit) {
  const number = Number(value || 0)
  return unit === 'in' ? Number((number * 2.54).toFixed(1)) : number
}

export function groupByDate(entries) {
  return entries.reduce((acc, entry) => {
    acc[entry.date] = acc[entry.date] || []
    acc[entry.date].push(entry)
    return acc
  }, {})
}

export function sum(entries, key) {
  return entries.reduce((total, entry) => total + Number(entry[key] || 0), 0)
}

export function formatNumber(value, digits = 0) {
  return Number(value || 0).toLocaleString(undefined, {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits
  })
}

