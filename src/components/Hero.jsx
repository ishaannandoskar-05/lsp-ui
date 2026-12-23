import { Link } from 'react-router-dom'
import { motion } from 'motion/react'
import ScrollBackground from './ScrollBackground'
import { Icon } from './ui'
import { useProducts } from '../lib/useProducts'

const item = (i) => ({ initial: { opacity: 0, y: 28 }, animate: { opacity: 1, y: 0 }, transition: { delay: 0.1 + i * 0.1, duration: 0.7, ease: [0.22, 1, 0.36, 1] } })

export default function Hero() {
  const { products } = useProducts()

  return (
    <ScrollBackground image="/hero.svg" initialHeight={100} finalHeight={45} scrollDistance={900} minHeight={40}
      intro={
        <div className="wrap">
          <motion.h1 {...item(0)}>One application.<br />A clearer path to your loan.</motion.h1>
          <motion.p {...item(1)}>Explore loan types, estimate your EMI and send your details to a partner institution. The lender makes the final decision.</motion.p>
          <motion.div className="cta" {...item(2)}>
            <Link to="/apply" className="btn primary lg">Apply Now</Link>
            <a href="#loans" className="btn outline lg">Explore Loans</a>
          </motion.div>
        </div>
      }
      outro={<div className="wrap"><h2>Pick what you need it for.</h2></div>}
      below={
        <div className="wrap quick">
          {products.map((l) => (
            <Link key={l.product_code || l.id} to={`/apply?loan=${l.id}`}><Icon d={l.icon} /><span>{l.name}</span><small>Start application →</small></Link>
          ))}
        </div>
      }
    />
  )
}
