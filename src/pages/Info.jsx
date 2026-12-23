import { useState } from 'react'
import { Link } from 'react-router-dom'
import { inr } from '../lib/finance'
import { useProducts } from '../lib/useProducts'
import { Field, Icon } from '../components/ui'
import HowItWorks from '../components/HowItWorks'
import PartnerBanks from '../components/PartnerBanks'
import FAQ from '../components/FAQ'

export function Loans() {
  const { products, loading, error } = useProducts()

  return (
    <section className="page wrap"><h1>Loan options</h1><p className="lead">Terms and rates are set by each lending institution.</p>
      {loading && <p>Loading active loan products...</p>}
      {error && <p className="fine" role="status">Showing cached product list ({error})</p>}
      {products.map((l) => (
        <article key={l.product_code || l.id} className="row">
          <Icon d={l.icon} />
          <div>
            <h2>{l.name}</h2>
            <p>{l.text}</p>
            {l.min_amount != null && (
              <p className="fine">
                Range: {inr(l.min_amount)} – {inr(l.max_amount)} · Tenure: {l.min_tenure_months}–{l.max_tenure_months} months · Base rate: {l.base_interest_rate}% p.a.
              </p>
            )}
            <p className="fine">Typical documents: {l.docs}.</p>
          </div>
          <Link className="btn primary" to={`/apply?loan=${l.id}`}>Apply</Link>
        </article>
      ))}
    </section>
  )
}
export function About() {
  return (<><section className="page wrap"><h1>About LoanEase</h1><p className="lead">LoanEase sits between applicants and lending institutions. We collect your application, forward it with your consent and keep the process easy to follow.</p><h2>Our objective</h2><p>To make finding and applying for a loan simpler and clearer. We do not lend money or decide on applications.</p></section><HowItWorks /></>)
}
export function Partners() {
  return (<><section className="page wrap"><h1>Partner banks</h1><p className="lead">Institution listings, loan products and disclosures will be published once partnerships are confirmed.</p></section><PartnerBanks /></>)
}
export function Contact() {
  const [errors, setErrors] = useState({})
  const [msg, setMsg] = useState('')
  const submit = (e) => {
    e.preventDefault()
    const d = Object.fromEntries(new FormData(e.currentTarget)), x = {}
    if (!d.name.trim()) x.name = 'Enter your name.'
    if (!/^\S+@\S+\.\S+$/.test(d.email)) x.email = 'Enter a valid email address.'
    if (d.message.trim().length < 10) x.message = 'Write at least 10 characters.'
    setErrors(x)
    setMsg(Object.keys(x).length ? '' : 'Your message passed validation. Sending is not connected yet, so it was not delivered.')
  }
  return (<>
    <section className="page wrap narrow"><h1>Contact us</h1><p>Support email (placeholder): support@loanease.example</p>
      <form onSubmit={submit} noValidate><Field id="name" label="Name" error={errors.name} /><Field id="email" label="Email" type="email" error={errors.email} /><Field id="message" label="Message" as="textarea" rows="5" error={errors.message} /><button className="btn primary">Send message</button><p role="status">{msg}</p></form>
    </section><FAQ /></>)
}
export function Legal({ type }) {
  const p = type === 'privacy'
  return (<section className="page wrap narrow"><h1>{p ? 'Privacy Policy' : 'Terms and Conditions'}</h1><p><strong>Draft placeholder.</strong> Have this reviewed by a qualified professional before launch.</p>
    <p>{p ? 'The final policy should state what data is collected, why, which institutions receive it, how long it is kept, how it is secured and how to withdraw consent.' : 'The final terms should state that LoanEase is an intermediary, that lenders make all decisions, and set out fees, responsibilities and dispute handling.'}</p></section>)
}
export function NotFound() { return <section className="page wrap"><h1>Page not found</h1><Link to="/" className="btn primary">Back to home</Link></section> }
