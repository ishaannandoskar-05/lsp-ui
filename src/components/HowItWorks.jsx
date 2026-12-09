import { useRef } from 'react'
import { motion, useScroll } from 'motion/react'
import { Reveal } from './ui'

const STEPS = [['Choose a loan', 'Pick the type that matches your need.'], ['Check eligibility', 'Get an indicative estimate.'], ['Submit your details', 'Fill in one application and review it.'], ['We forward it', 'With your consent, LoanEase sends it to a suitable partner institution.'], ['The institution reviews', 'The lender assesses your application and decides.'], ['You get an update', 'Follow the status of your application.']]

export default function HowItWorks() {
  const ref = useRef(null)
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start 75%', 'end 60%'] })
  return (
    <section className="section" id="how">
      <div className="wrap split top">
        <div className="sticky"><h2>How LoanEase works</h2><p className="lead">Six steps, and you always know who is doing what.</p></div>
        <ol className="steps" ref={ref}>
          <motion.span className="rail" style={{ scaleY: scrollYProgress }} aria-hidden="true" />
          {STEPS.map(([t, d], i) => <li key={t}><Reveal><b>{i + 1}</b><div><h3>{t}</h3><p>{d}</p></div></Reveal></li>)}
        </ol>
      </div>
    </section>
  )
}
