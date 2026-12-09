import { useState } from 'react'
import { emi, inr } from '../lib/finance'
import { Reveal } from './ui'

function Slider({ id, label, value, set, min, max, step }) {
  const clamp = () => set(Math.min(max, Math.max(min, Number(value) || min)))
  return (
    <div className="slider">
      <div><label htmlFor={id}>{label}</label>
        <input id={id} type="number" min={min} max={max} step={step} value={value} onChange={(e) => set(e.target.value)} onBlur={clamp} /></div>
      <input type="range" aria-label={`${label} slider`} min={min} max={max} step={step} value={Number(value) || min} onChange={(e) => set(+e.target.value)} />
    </div>
  )
}

export default function EMICalculator() {
  const [amount, setAmount] = useState(500000)
  const [rate, setRate] = useState(10.5)
  const [years, setYears] = useState(5)
  const P = Math.max(0, +amount || 0), n = Math.max(1, Math.round((+years || 1) * 12))
  const monthly = emi(P, Math.max(0, +rate || 0), n)
  const total = monthly * n
  const share = total ? P / total : 1

  return (
    <section className="section dark" id="emi">
      <div className="wrap split">
        <Reveal>
          <h2>Plan your monthly EMI</h2>
          <Slider id="amt" label="Loan amount (₹)" value={amount} set={setAmount} min={50000} max={10000000} step={10000} />
          <Slider id="rate" label="Interest rate (% a year)" value={rate} set={setRate} min={1} max={30} step={0.1} />
          <Slider id="yrs" label="Tenure (years)" value={years} set={setYears} min={1} max={30} step={1} />
        </Reveal>
        <Reveal delay={0.1}>
          <div className="emi-out" aria-live="polite">
            <p className="label">Monthly EMI</p>
            <p className="big">{inr(monthly)}</p>
            <div className="bar" aria-hidden="true"><span style={{ transform: `scaleX(${share})` }} /></div>
            <dl>
              <div><dt><i className="key a" />Principal</dt><dd>{inr(P)}</dd></div>
              <div><dt><i className="key b" />Total interest</dt><dd>{inr(total - P)}</dd></div>
              <div><dt>Total repayment</dt><dd>{inr(total)}</dd></div>
            </dl>
            <p className="fine">Illustrative only. Fees and the lender's actual rate are not included.</p>
          </div>
        </Reveal>
      </div>
    </section>
  )
}
