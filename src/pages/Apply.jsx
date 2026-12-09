import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { motion } from 'motion/react'
import { LOANS } from '../lib/data'
import { inr } from '../lib/finance'
import { Field } from '../components/ui'
import { saveApplication } from '../lib/store'

const STEPS = ['Applicant', 'Employment', 'Finances', 'Loan', 'Documents', 'Review']
const FIELDS = [
  [['name', 'Full name', { autoComplete: 'name' }], ['email', 'Email', { type: 'email', autoComplete: 'email' }], ['phone', '10-digit mobile number', { type: 'tel', autoComplete: 'tel' }], ['city', 'City', {}]],
  [['employment', 'Employment type', { options: ['Salaried', 'Self-employed', 'Student', 'Other'] }], ['employer', 'Employer, business or college', {}], ['experience', 'Years in current role', { type: 'number', min: 0 }]],
  [['income', 'Monthly income (₹)', { type: 'number', min: 0 }], ['obligations', 'Existing monthly obligations (₹)', { type: 'number', min: 0 }]],
  [['loan', 'Loan type', { options: LOANS.map((l) => l.name) }], ['amount', 'Loan amount (₹)', { type: 'number', min: 1 }], ['tenure', 'Tenure (years)', { type: 'number', min: 1, max: 30 }]],
]

function validate(step, d, files) {
  const e = {}
  if (step < 4) for (const [k, label, o] of FIELDS[step]) {
    const v = String(d[k] ?? '').trim()
    if (!v) e[k] = `${label} is required.`
    else if (o.type === 'number' && !(+v >= (o.min ?? 0) && +v <= (o.max ?? Infinity))) e[k] = o.max ? `Enter a value from ${o.min} to ${o.max}.` : `Enter ${o.min} or more.`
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
  const preset = LOANS.find((l) => l.id === params.get('loan'))?.name ?? ''
  const [step, setStep] = useState(0)
  const [data, setData] = useState({ loan: preset })
  const [files, setFiles] = useState([])
  const [errors, setErrors] = useState({})
  const [done, setDone] = useState(null)
  const heading = useRef(null)
  const moved = useRef(false)
  useEffect(() => { if (moved.current) heading.current?.focus() }, [step])
  useEffect(() => { if (preset) setData((d) => ({ ...d, loan: preset })) }, [preset])

  const set = (e) => setData({ ...data, [e.target.name]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const go = (n) => { moved.current = true; setErrors({}); setStep(n) }
  const submit = (e) => {
    e.preventDefault()
    const found = validate(step, data, files)
    setErrors(found)
    if (Object.keys(found).length) { const first = Object.keys(found)[0]; setTimeout(() => document.getElementById(first)?.focus()); return }
    if (step < 5) go(step + 1)
    else setDone(saveApplication(data.loan))
  }

  if (done) return (
    <section className="page wrap narrow"><h1>Application recorded (demo)</h1>
      <p>Reference: <strong>{done.ref}</strong></p>
      <p>No backend is connected yet, so nothing has been sent to any institution. Only the reference, loan type and date are saved in this browser.</p>
      <Link className="btn primary" to="/track">Track application</Link></section>
  )

  return (
    <section className="page wrap narrow">
      <h1>Loan application</h1>
      <ol className="progress">{STEPS.map((s, i) => <li key={s} className={i <= step ? 'on' : ''} aria-current={i === step ? 'step' : undefined}><span>{s}</span></li>)}</ol>
      <motion.form key={step} onSubmit={submit} noValidate initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }}>
        <h2 ref={heading} tabIndex="-1">Step {step + 1} of 6: {STEPS[step]}</h2>
        {step < 4 && <div className="form-grid">{FIELDS[step].map(([k, label, o]) => o.options
          ? <Field key={k} id={k} label={label} as="select" value={data[k] ?? ''} onChange={set} error={errors[k]}><option value="">Select</option>{o.options.map((v) => <option key={v}>{v}</option>)}</Field>
          : <Field key={k} id={k} label={label} {...o} value={data[k] ?? ''} onChange={set} error={errors[k]} />)}</div>}
        {step === 4 && <>
          <Field id="files" label="Identity and income documents (PDF, JPG, PNG, max 5 MB each)" type="file" multiple accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => setFiles([...e.target.files])} error={errors.files} />
          <ul>{files.map((f) => <li key={f.name}>{f.name}</li>)}</ul>
          <p className="fine">Demo: files stay on your device and are not uploaded.</p>
        </>}
        {step === 5 && <>
          <dl className="review">{FIELDS.flat().map(([k, label]) => <div key={k}><dt>{label}</dt><dd>{['income', 'obligations', 'amount'].includes(k) ? inr(+data[k]) : data[k]}</dd></div>)}<div><dt>Documents</dt><dd>{files.map((f) => f.name).join(', ')}</dd></div></dl>
          <label className="check"><input type="checkbox" id="consent" name="consent" checked={!!data.consent} onChange={set} />I consent to LoanEase forwarding this information and my documents to a suitable partner institution for review. I understand that the institution makes the decision.</label>
          {errors.consent && <p className="error" role="alert">{errors.consent}</p>}
        </>}
        <div className="cta">
          {step > 0 && <button type="button" className="btn ghost" onClick={() => go(step - 1)}>Back</button>}
          <button className="btn primary">{step === 5 ? 'Submit application' : 'Continue'}</button>
        </div>
      </motion.form>
    </section>
  )
}
