import { useState } from 'react'
import { Link } from 'react-router-dom'
import { eligibility, inr, ASSUME } from '../lib/finance'
import { Field, Reveal } from './ui'

export default function EligibilityCalculator() {
  const [f, setF] = useState({ income: '60000', type: 'salaried', obligations: '8000', amount: '800000' })
  const set = (e) => setF({ ...f, [e.target.name]: e.target.value })
  const n = { income: +f.income, type: f.type, obligations: +f.obligations, amount: +f.amount }
  const valid = n.income > 0 && n.obligations >= 0 && n.amount > 0
  const r = valid ? eligibility(n) : null

  return (
    <section className="section tint" id="eligibility">
      <div className="wrap split">
        <Reveal>
          <h2>Check your eligibility estimate</h2>
          <div className="form-grid">
            <Field id="income" label="Monthly income (₹)" type="number" min="0" inputMode="numeric" value={f.income} onChange={set} />
            <Field id="type" label="Employment type" as="select" value={f.type} onChange={set}>
              <option value="salaried">Salaried</option><option value="self">Self-employed</option>
            </Field>
            <Field id="obligations" label="Existing monthly obligations (₹)" type="number" min="0" inputMode="numeric" value={f.obligations} onChange={set} />
            <Field id="amount" label="Desired loan amount (₹)" type="number" min="0" inputMode="numeric" value={f.amount} onChange={set} />
          </div>
        </Reveal>
        <Reveal delay={0.1}>
          <div className="result" aria-live="polite">
            {!r ? <p>Enter your income and desired amount to see an estimate.</p> : (
              <>
                <p className="label">Indicative maximum</p>
                <p className="big">{inr(r.max)}</p>
                <div className="meter" aria-hidden="true"><span style={{ transform: `scaleX(${Math.min(1, r.max / n.amount)})` }} /></div>
                <p><strong>{r.within ? 'Your requested amount is within this estimate.' : r.max ? 'Your requested amount is above this estimate.' : 'Your current obligations leave no room in this estimate.'}</strong></p>
                <p>EMI for {inr(n.amount)}: {inr(r.needed)} a month.</p>
                <p className="fine">Not a bank approval. Assumes {ASSUME.rate}% yearly interest over {ASSUME.months} months, with total EMIs capped at {ASSUME.share[f.type] * 100}% of income. Lenders use their own rules.</p>
                <Link to="/apply" className="btn primary">Continue to application</Link>
              </>
            )}
          </div>
        </Reveal>
      </div>
    </section>
  )
}
