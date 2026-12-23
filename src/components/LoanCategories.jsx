import { Link } from 'react-router-dom'
import { inr } from '../lib/finance'
import { useProducts } from '../lib/useProducts'
import { Icon, Reveal } from './ui'

export default function LoanCategories() {
  const { products } = useProducts()

  return (
    <section className="section" id="loans">
      <div className="wrap">
        <Reveal><h2>Loans for the thing in front of you</h2></Reveal>
        <div className="cats">
          {products.map((l, i) => (
            <Reveal key={l.product_code || l.id} delay={i * 0.06} className={`cat cat-${l.id}`}>
              <Link to={`/apply?loan=${l.id}`}>
                <Icon d={l.icon} />
                <h3>{l.name}</h3>
                <p>{l.text}</p>
                {l.base_interest_rate != null && (
                  <p className="fine">From {l.base_interest_rate}% p.a. · {inr(l.min_amount)} – {inr(l.max_amount)}</p>
                )}
                <span className="more">Explore {l.name.toLowerCase()} →</span>
              </Link>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  )
}
