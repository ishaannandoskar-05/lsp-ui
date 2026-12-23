import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Field } from '../components/ui'
import { applicationsApi } from '../lib/api'
import { useAuth } from '../lib/authContext'
import { inr } from '../lib/finance'

const EDITABLE_STATUSES = new Set(['DRAFT', 'SUBMITTED'])
const WITHDRAWABLE_STATUSES = new Set(['DRAFT', 'SUBMITTED', 'KYC_PENDING', 'UNDER_REVIEW'])

export default function Track() {
  const { isAuthenticated, initializing } = useAuth()
  const [apps, setApps] = useState([])
  const [details, setDetails] = useState({})
  const [editingNo, setEditingNo] = useState(null)
  const [editForm, setEditForm] = useState({ amount: '', tenure: '', purpose: '' })
  const [editErrors, setEditErrors] = useState({})
  const [busyNo, setBusyNo] = useState('')
  const [statusMsg, setStatusMsg] = useState('')
  const [error, setError] = useState('')
  const [loaded, setLoaded] = useState(false)
  const loading = !initializing && isAuthenticated && !loaded && !error

  useEffect(() => {
    if (initializing || !isAuthenticated) return
    let active = true
    applicationsApi
      .list()
      .then((result) => {
        if (!active) return
        setApps(result.data.applications)
        setError('')
      })
      .catch((err) => {
        if (active) setError(err?.message || 'Could not load applications.')
      })
      .finally(() => {
        if (active) setLoaded(true)
      })
    return () => {
      active = false
    }
  }, [initializing, isAuthenticated])

  const openDetails = async (applicationNo) => {
    setError('')
    try {
      const result = await applicationsApi.get(applicationNo)
      setDetails((current) => ({ ...current, [applicationNo]: result.data.application }))
    } catch (err) {
      setError(err?.message || 'Could not load application details.')
    }
  }

  const startEdit = (app) => {
    setStatusMsg('')
    setError('')
    setEditErrors({})
    setEditingNo(app.application_no)
    setEditForm({
      amount: String(Number(app.requested_amount)),
      tenure: String(Math.max(1, Math.round(app.requested_tenure_months / 12))),
      purpose: app.purpose || '',
    })
  }

  const submitEdit = async (e, applicationNo) => {
    e.preventDefault()
    setError('')
    setStatusMsg('')
    const localErrors = {}
    if (!(+editForm.amount > 0)) localErrors.amount = 'Enter a valid loan amount.'
    if (!Number.isInteger(Number(editForm.tenure)) || Number(editForm.tenure) <= 0) {
      localErrors.tenure = 'Enter a positive whole number of years.'
    }
    if (!editForm.purpose.trim()) localErrors.purpose = 'Purpose cannot be blank.'
    setEditErrors(localErrors)
    if (Object.keys(localErrors).length) return

    setBusyNo(applicationNo)
    try {
      const result = await applicationsApi.update(applicationNo, {
        amount: Number(editForm.amount),
        tenure: Number(editForm.tenure),
        purpose: editForm.purpose.trim(),
      })
      const updated = result.data.application
      setApps((prev) => prev.map((item) => (item.application_no === applicationNo ? updated : item)))
      setDetails((prev) => ({ ...prev, [applicationNo]: updated }))
      setEditingNo(null)
      setStatusMsg(`Updated application ${applicationNo}.`)
    } catch (err) {
      const fieldDetails = err?.details
      if (fieldDetails && typeof fieldDetails === 'object') setEditErrors(fieldDetails)
      setError(err?.message || 'Could not update application.')
    } finally {
      setBusyNo('')
    }
  }

  const withdrawApplication = async (applicationNo) => {
    setError('')
    setStatusMsg('')
    setBusyNo(applicationNo)
    try {
      const result = await applicationsApi.update(applicationNo, { action: 'withdraw' })
      const updated = result.data.application
      setApps((prev) => prev.map((item) => (item.application_no === applicationNo ? updated : item)))
      setDetails((prev) => ({ ...prev, [applicationNo]: updated }))
      if (editingNo === applicationNo) setEditingNo(null)
      setStatusMsg(`Application ${applicationNo} has been withdrawn.`)
    } catch (err) {
      setError(err?.message || 'Could not withdraw application.')
    } finally {
      setBusyNo('')
    }
  }

  if (initializing) {
    return (
      <section className="page wrap narrow">
        <h1>Application tracking</h1>
        <p role="status">Checking your session...</p>
      </section>
    )
  }

  if (!isAuthenticated) {
    return (
      <section className="page wrap narrow">
        <h1>Application tracking</h1>
        <p>Please log in to see your applications.</p>
        <Link to="/login" className="btn primary">Go to login</Link>
      </section>
    )
  }

  return (
    <section className="page wrap narrow">
      <h1>Application tracking</h1>
      {loading && <p role="status">Loading applications...</p>}
      {statusMsg && <p role="status">{statusMsg}</p>}
      {error && <p className="error" role="alert">{error}</p>}
      {!loading && !apps.length && (
        <>
          <p>No applications yet.</p>
          <Link to="/apply" className="btn primary">Start an application</Link>
        </>
      )}
      {apps.map((a) => (
        <article key={a.application_no} className="track">
          <h2>{a.product_name || a.product_code || 'Loan application'}</h2>
          <dl className="review">
            <div><dt>Reference</dt><dd>{a.application_no}</dd></div>
            <div><dt>Status</dt><dd>{a.status}</dd></div>
            <div><dt>Amount</dt><dd>{inr(Number(a.requested_amount))}</dd></div>
            <div><dt>Tenure</dt><dd>{a.requested_tenure_months} months</dd></div>
            {a.base_interest_rate != null && (
              <div><dt>Indicative base rate</dt><dd>{a.base_interest_rate}% p.a.</dd></div>
            )}
            {a.purpose && <div><dt>Purpose</dt><dd>{a.purpose}</dd></div>}
            <div><dt>Submitted</dt><dd>{a.created_at ? new Date(a.created_at).toLocaleDateString('en-IN', { dateStyle: 'medium' }) : ''}</dd></div>
            {a.updated_at && (
              <div><dt>Last updated</dt><dd>{new Date(a.updated_at).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}</dd></div>
            )}
          </dl>

          {editingNo === a.application_no ? (
            <form onSubmit={(e) => submitEdit(e, a.application_no)} noValidate>
              <div className="form-grid">
                <Field
                  id={`edit-amount-${a.application_no}`}
                  label="Loan amount (₹)"
                  type="number"
                  min="1"
                  value={editForm.amount}
                  onChange={(e) => setEditForm((f) => ({ ...f, amount: e.target.value }))}
                  error={editErrors.amount}
                />
                <Field
                  id={`edit-tenure-${a.application_no}`}
                  label="Tenure (years)"
                  type="number"
                  min="1"
                  max="30"
                  value={editForm.tenure}
                  onChange={(e) => setEditForm((f) => ({ ...f, tenure: e.target.value }))}
                  error={editErrors.tenure}
                />
              </div>
              <Field
                id={`edit-purpose-${a.application_no}`}
                label="Purpose"
                value={editForm.purpose}
                onChange={(e) => setEditForm((f) => ({ ...f, purpose: e.target.value }))}
                error={editErrors.purpose}
              />
              <div className="cta">
                <button type="submit" className="btn primary" disabled={busyNo === a.application_no}>
                  {busyNo === a.application_no ? 'Saving...' : 'Save changes'}
                </button>
                <button type="button" className="btn ghost" onClick={() => setEditingNo(null)}>
                  Cancel
                </button>
              </div>
            </form>
          ) : (
            <div className="cta">
              <button type="button" className="btn ghost" onClick={() => openDetails(a.application_no)}>
                View history
              </button>
              {EDITABLE_STATUSES.has(a.status) && (
                <button type="button" className="btn ghost" onClick={() => startEdit(a)}>
                  Edit
                </button>
              )}
              {WITHDRAWABLE_STATUSES.has(a.status) && (
                <button
                  type="button"
                  className="btn ghost"
                  disabled={busyNo === a.application_no}
                  onClick={() => withdrawApplication(a.application_no)}
                >
                  {busyNo === a.application_no ? 'Withdrawing...' : 'Withdraw'}
                </button>
              )}
            </div>
          )}

          {details[a.application_no] && (
            <ol className="progress">
              {details[a.application_no].status_history.map((h, index) => (
                <li key={`${h.changed_at}-${index}`} className="on">
                  <span>{h.new_status}</span>
                </li>
              ))}
            </ol>
          )}
        </article>
      ))}
    </section>
  )
}
