// Demo storage only. Never keep personal or financial details in localStorage.
const KEY = 'loanease.applications'
export function listApplications() {
  try { return JSON.parse(localStorage.getItem(KEY)) || [] } catch { return [] }
}
export function saveApplication(loan) {
  const item = { ref: 'LE-' + Date.now().toString(36).toUpperCase(), loan, date: new Date().toISOString() }
  try { localStorage.setItem(KEY, JSON.stringify([item, ...listApplications()])) } catch { /* storage blocked */ }
  return item
}
