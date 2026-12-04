export function emi(principal, annualRate, months) {
  const r = annualRate / 1200
  if (!r) return principal / months
  const f = (1 + r) ** months
  return (principal * r * f) / (f - 1)
}
// Inverse of emi(): the largest principal a monthly payment can service.
export function principalFor(payment, annualRate, months) {
  const r = annualRate / 1200
  return r ? (payment * (1 - (1 + r) ** -months)) / r : payment * months
}
export const ASSUME = { rate: 11, months: 60, share: { salaried: 0.5, self: 0.4 } }
export function eligibility({ income, type, obligations, amount }) {
  const room = Math.max(0, income * ASSUME.share[type] - obligations)
  const max = principalFor(room, ASSUME.rate, ASSUME.months)
  return { max, needed: emi(amount, ASSUME.rate, ASSUME.months), room, within: amount <= max }
}
export const inr = (n) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n)
