import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { motion } from 'motion/react'
import { inr } from '../lib/finance'
import { Field } from '../components/ui'
import { applicationsApi } from '../lib/api'
import { useAuth } from '../lib/authContext'
import { useProducts } from '../lib/useProducts'

const STEPS = ['Applicant', 'Employment', 'Finances', 'Loan', 'Documents', 'Review']

const DB_EMP_TO_LABEL = {
  SALARIED: 'Salaried',
  SELF_EMPLOYED: 'Self-employed',
  BUSINESS: 'Business Owner',
  RETIRED: 'Retired',
}

const ERROR_FIELDS = [
  ['name', 'Full name', 0], ['email', 'Email', 0], ['phone', 'Mobile number', 0], ['city', 'City', 0],
  ['employment', 'Employment type', 1], ['employer', 'Employer or business name', 1], ['experience', 'Years in current role', 1],
  ['income', 'Monthly income', 2], ['obligations', 'Existing obligations', 2],
  ['loan', 'Loan type', 3], ['amount', 'Loan amount', 3], ['tenure', 'Tenure', 3], ['purpose', 'Purpose', 3],
  ['files', 'Documents', 4], ['consent', 'Consent', 5],
]
const ERROR_META = Object.fromEntries(ERROR_FIELDS.map(([key, label, step]) => [key, { label, step }]))

function normalizeApiErrors(err) {
  const details = err?.details
  if (details && typeof details === 'object' && !Array.isArray(details)) return details
  if (Array.isArray(details)) return { form: details.join(' ') }
  if (typeof details === 'string') return { form: details }
  return {}
}

function buildSteps(products, selectedProduct) {
  const minAmount = selectedProduct?.min_amount ?? 1
  const maxAmount = selectedProduct?.max_amount
  const minYears = selectedProduct?.min_tenure_months
    ? Math.max(1, Math.ceil(selectedProduct.min_tenure_months / 12))
    : 1
  const maxYears = selectedProduct?.max_tenure_months
    ? Math.floor(selectedProduct.max_tenure_months / 12)
    : 30

  return [
    [['name', 'Full name', { autoComplete: 'name' }], ['email', 'Email', { type: 'email', autoComplete: 'email' }], ['phone', '10-digit mobile number', { type: 'tel', autoComplete: 'tel' }], ['city', 'City', {}]],
    [['employment', 'Employment type', { options: ['Salaried', 'Self-employed', 'Business Owner', 'Retired'] }], ['employer', 'Employer or business name', {}], ['experience', 'Years in current role', { type: 'number', min: 0 }]],
    [['income', 'Monthly income (₹)', { type: 'number', min: 0 }], ['obligations', 'Existing monthly obligations (₹)', { type: 'number', min: 0 }]],
    [
      ['loan', 'Loan type', { options: products.map((l) => l.name) }],
      ['amount', 'Loan amount (₹)', { type: 'number', min: minAmount, ...(maxAmount ? { max: maxAmount } : {}) }],
      ['tenure', 'Tenure (years)', { type: 'number', min: minYears, max: maxYears }],
      ['purpose', 'Purpose (optional)', { maxLength: 300, optional: true }],
    ],
  ]
}

function validate(step, d, files, fieldSteps) {
  const e = {}
  if (step < 4) {
    for (const [k, label, o] of fieldSteps[step]) {
      const v = String(d[k] ?? '').trim()
      if (!v) {
        if (!o.optional) e[k] = `${label} is required.`
      } else if (o.type === 'number' && !(+v >= (o.min ?? 0) && +v <= (o.max ?? Infinity))) {
        e[k] = o.max ? `Enter a value from ${o.min} to ${o.max}.` : `Enter ${o.min} or more.`
      }
    }
  }
  if (step === 0) {
    if (d.email && !/^\S+@\S+\.\S+$/.test(d.email)) e.email = 'Enter a valid email address.'
    if (d.phone && !/^[6-9]\d{9}$/.test(d.phone)) e.phone = 'Enter a valid 10-digit mobile number.'
  }
  if (step === 4) {
    if (!files.length) e.files = 'Choose at least one document.'
    else if (files.some((f) => f.size > 5 * 1024 * 1024 || !/\.(pdf|jpe?g|png)$/i.test(f.name))) e.files = 'Use PDF, JPG or PNG files up to 5 MB each.'
  }
  if (step === 5 && !d.consent) e.consent = 'Your consent is needed before anything can be forwarded.'
  return e
}

export default function Apply() {
  const [params] = useSearchParams()
  const { isAuthenticated, initializing, user, refreshUser } = useAuth()
  const { products } = useProducts()
  const requestedParam = (params.get('loan') || '').toLowerCase()
  const preset =
    products.find(
      (l) =>
        l.id === requestedParam ||
        l.product_code?.toLowerCase() === requestedParam ||
        l.product_type?.toLowerCase() === requestedParam,
    )?.name ?? ''

  const [step, setStep] = useState(0)
  const [overrides, setOverrides] = useState({})
  const [files, setFiles] = useState([])
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(null)
  const heading = useRef(null)
  const moved = useRef(false)
  const submitting = useRef(false)

  useEffect(() => {
    if (moved.current) heading.current?.focus()
  }, [step])

  const data = useMemo(() => {
    const profileDefaults = user
      ? {
          name: user.full_name || '',
          email: user.email || '',
          phone: (user.phone_number || '').replace(/^\+91/, ''),
          employment: DB_EMP_TO_LABEL[user.income_profile?.employment_type] || '',
          employer: user.income_profile?.employer_name || '',
          income: user.income_profile?.monthly_income ? String(Number(user.income_profile.monthly_income)) : '',
          obligations: user.income_profile?.existing_emi ? String(Number(user.income_profile.existing_emi)) : '',
        }
      : {}
    return {
      ...profileDefaults,
      ...(preset ? { loan: preset } : {}),
      ...overrides,
    }
  }, [user, preset, overrides])

  const selectedProduct = products.find((p) => p.name === data.loan) || null
  const fieldSteps = useMemo(() => buildSteps(products, selectedProduct), [products, selectedProduct])

  const set = (e) =>
    setOverrides((prev) => ({
      ...prev,
      [e.target.name]: e.target.type === 'checkbox' ? e.target.checked : e.target.value,
    }))
  const go = (n) => {
    moved.current = true
    setErrors({})
    setFormError('')
    setStep(n)
  }
  const focusFirstError = (found) => {
    const first = Object.keys(found)[0]
    setTimeout(() => {
      const target = document.getElementById(first) || document.getElementById('error-summary') || document.getElementById('form-error')
      target?.focus()
    })
  }

  const submit = async (e) => {
    e.preventDefault()
    if (submitting.current) return
    setFormError('')
    const found = validate(step, data, files, fieldSteps)
    setErrors(found)
    if (Object.keys(found).length) {
      focusFirstError(found)
      return
    }
    if (step < 5) {
      go(step + 1)
      return
    }

    submitting.current = true
    setBusy(true)
    try {
      const result = await applicationsApi.create({
        loan: selectedProduct?.product_code || data.loan,
        amount: Number(data.amount),
        tenure: Number(data.tenure),
        income: Number(data.income),
        obligations: Number(data.obligations),
        employment: data.employment,
        employer: data.employer,
        ...(data.purpose?.trim() ? { purpose: data.purpose.trim() } : {}),
      })
      setDone(result.data)
      refreshUser().catch(() => {})
    } catch (err) {
      const apiErrors = normalizeApiErrors(err)
      setErrors(apiErrors)
      setFormError(err?.message || 'Could not submit the application.')
      focusFirstError(apiErrors)
    } finally {
      submitting.current = false
      setBusy(false)
    }
  }

  if (initializing) {
    return (
      <section className="page wrap narrow">
        <h1>Loan application</h1>
        <p role="status">Checking your session...</p>
      </section>
    )
  }

  if (done) {
    return (
      <section className="page wrap narrow">
        <h1>Application submitted</h1>
        <p>Reference: <strong>{done.application_no}</strong></p>
        <p>Product: <strong>{done.product_name || done.product_code}</strong></p>
        <p>Status: <strong>{done.status}</strong></p>
        <p className="fine">Documents stay on your device in this preview; application and income records are saved in PostgreSQL.</p>
        <Link className="btn primary" to="/track">Track application</Link>
      </section>
    )
  }

  if (!isAuthenticated) {
    return (
      <section className="page wrap narrow">
        <h1>Loan application</h1>
        <p>Please log in before applying.</p>
        <Link className="btn primary" to="/login">Go to login</Link>
      </section>
    )
  }

  return (
    <section className="page wrap narrow">
      <h1>Loan application</h1>
      <ol className="progress">{STEPS.map((s, i) => <li key={s} className={i <= step ? 'on' : ''} aria-current={i === step ? 'step' : undefined}><span>{s}</span></li>)}</ol>
      <motion.form key={step} onSubmit={submit} noValidate initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
        <h2 ref={heading} tabIndex="-1">Step {step + 1} of 6: {STEPS[step]}</h2>
        {step < 4 && (
          <>
            {step === 3 && selectedProduct?.min_amount != null && (
              <p className="fine">
                {selectedProduct.name}: {inr(selectedProduct.min_amount)} – {inr(selectedProduct.max_amount)}, {Math.ceil(selectedProduct.min_tenure_months / 12)}–{Math.floor(selectedProduct.max_tenure_months / 12)} years, base rate {selectedProduct.base_interest_rate}% p.a.
              </p>
            )}
            <div className="form-grid">
              {fieldSteps[step].map(([k, label, o]) =>
                o.options ? (
                  <Field key={k} id={k} label={label} as="select" value={data[k] ?? ''} onChange={set} error={errors[k]}>
                    <option value="">Select</option>
                    {o.options.map((v) => <option key={v}>{v}</option>)}
                  </Field>
                ) : (
                  <Field key={k} id={k} label={label} {...o} value={data[k] ?? ''} onChange={set} error={errors[k]} />
                ),
              )}
            </div>
          </>
        )}
        {step === 4 && (
          <>
            <Field id="files" label="Identity and income documents (PDF, JPG, PNG, max 5 MB each)" type="file" multiple accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => setFiles([...e.target.files])} error={errors.files} />
            <ul>{files.map((f) => <li key={f.name}>{f.name}</li>)}</ul>
            <p className="fine">Demo: files stay on your device and are not uploaded.</p>
          </>
        )}
        {step === 5 && (
          <>
            <dl className="review">
              {fieldSteps.flat().map(([k, label]) => (
                <div key={k}>
                  <dt>{label}</dt>
                  <dd>{['income', 'obligations', 'amount'].includes(k) && data[k] ? inr(+data[k]) : (data[k] || '—')}</dd>
                </div>
              ))}
              <div><dt>Documents</dt><dd>{files.map((f) => f.name).join(', ')}</dd></div>
            </dl>
            <label className="check"><input type="checkbox" id="consent" name="consent" checked={!!data.consent} onChange={set} />I consent to LoanEase forwarding this information and my documents to a suitable partner institution for review. I understand that the institution makes the decision.</label>
            {errors.consent && <p className="error" role="alert">{errors.consent}</p>}
          </>
        )}
        {Object.entries(errors).filter(([key]) => key !== 'form').length > 0 && (
          <div id="error-summary" className="error-summary" role="alert" tabIndex={-1}>
            <strong>Please fix the following before submitting:</strong>
            <ul>
              {Object.entries(errors).filter(([key]) => key !== 'form').map(([key, message]) => {
                const meta = ERROR_META[key] || { label: key, step }
                return <li key={key}><button type="button" onClick={() => go(meta.step)}>{meta.label}</button>: {String(message)}</li>
              })}
            </ul>
          </div>
        )}
        {(formError || errors.form) && <p id="form-error" className="error" role="alert" tabIndex={-1}>{formError || errors.form}</p>}
        <div className="cta">
          {step > 0 && <button type="button" className="btn ghost" onClick={() => go(step - 1)}>Back</button>}
          <button type="submit" className="btn primary" disabled={busy} aria-busy={busy}>{busy ? 'Submitting...' : step === 5 ? 'Submit application' : 'Continue'}</button>
        </div>
      </motion.form>
    </section>
  )
}
