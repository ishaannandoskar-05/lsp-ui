import { Reveal } from './ui'
export default function PartnerBanks() {
  return (
    <section className="section warm">
      <div className="wrap">
        <Reveal><h2>Partner institutions</h2><p className="lead">Partner details have not been added yet. The slots below are placeholders.</p></Reveal>
        <ul className="banks">{[1, 2, 3, 4, 5].map((i) => <li key={i}><span>Partner logo {i}</span><small>Placeholder</small></li>)}</ul>
      </div>
    </section>
  )
}
