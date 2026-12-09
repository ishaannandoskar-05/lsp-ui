import { Reveal } from './ui'
export default function Testimonials() {
  return (
    <section className="section tint">
      <div className="wrap">
        <Reveal><h2>Applicant stories</h2></Reveal>
        <Reveal><figure className="quote"><span className="tag">Placeholder, not a real testimonial</span>
          <blockquote>A verified applicant's experience will appear here once one is collected with permission.</blockquote>
          <figcaption>Applicant name · Loan type · City</figcaption></figure></Reveal>
      </div>
    </section>
  )
}
