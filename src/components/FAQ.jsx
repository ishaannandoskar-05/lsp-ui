import { useState } from 'react'
import { FAQS } from '../lib/data'

export default function FAQ() {
  const [open, setOpen] = useState(0)
  return (
    <section className="section" id="faqs">
      <div className="wrap split top">
        <h2 className="sticky">Frequently asked questions</h2>
        <div className="faq">
          {FAQS.map(([q, a], i) => (
            <div key={q} className={`qa ${open === i ? 'open' : ''}`}>
              <h3><button aria-expanded={open === i} aria-controls={`a${i}`} onClick={() => setOpen(open === i ? -1 : i)}>{q}<span aria-hidden="true">+</span></button></h3>
              <div className="answer" id={`a${i}`}><div><p>{a}</p></div></div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
