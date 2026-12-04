import { Link } from 'react-router-dom'
import { LOANS } from '../lib/data'
import { Icon, Reveal } from './ui'

export default function LoanCategories() {
  return (
    <section className="section" id="loans">
      <div className="wrap">
        <Reveal><h2>Loans for the thing in front of you</h2></Reveal>
        <div className="cats">
          {LOANS.map((l, i) => (
            <Reveal key={l.id} delay={i * 0.06} className={`cat cat-${l.id}`}>
              <Link to={`/apply?loan=${l.id}`}>
                <Icon d={l.icon} />
                <h3>{l.name}</h3>
                <p>{l.text}</p>
                <span className="more">Explore {l.name.toLowerCase()} →</span>
              </Link>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  )
}
