import { Reveal } from './ui'
const ITEMS = [['A simpler application', 'Enter your details once, review them, then submit.'], ['Several loan types', 'Personal, home, education, business and vehicle loans in one place.'], ['Fully digital', 'Start and follow your application from your phone or computer.'], ['Plain information', 'Estimates show the assumptions behind them.'], ['Consent comes first', 'Nothing is forwarded to an institution without your explicit agreement.']]
export default function Why() {
  return (
    <section className="section">
      <div className="wrap split top">
        <h2 className="sticky">Why choose LoanEase?</h2>
        <ul className="why">{ITEMS.map(([t, d]) => <li key={t}><Reveal><h3>{t}</h3><p>{d}</p></Reveal></li>)}</ul>
      </div>
    </section>
  )
}
