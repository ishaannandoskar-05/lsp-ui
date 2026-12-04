import { useRef } from 'react'
import { motion, useScroll, useSpring, useTransform, useReducedMotion } from 'motion/react'
import useMedia from '../lib/useMedia'

/*
  Heights are percentages of the viewport. The outer track reserves all its space up front,
  so nothing below moves while the background shrinks. Only clip-path, transform and opacity change.
*/
export default function ScrollBackground({ image, initialHeight = 100, finalHeight = 45, scrollDistance = 900, minHeight = 40, intro, outro, below }) {
  const ref = useRef(null)
  const reduced = useReducedMotion()
  const roomy = useMedia('(min-width: 900px) and (min-height: 640px)')
  const { scrollY } = useScroll()
  const raw = useTransform(() => {
    const top = ref.current ? ref.current.offsetTop : 0
    return Math.min(1, Math.max(0, (scrollY.get() - top) / scrollDistance))
  })
  const p = useSpring(raw, { stiffness: 140, damping: 30, restDelta: 0.001 })
  const end = Math.max(finalHeight, minHeight)
  const clipPath = useTransform(p, (v) => `inset(0 0 ${100 - (initialHeight + (end - initialHeight) * v)}% 0)`)
  const scale = useTransform(p, [0, 1], [1.2, 1])
  const imageY = useTransform(p, [0, 1], ['0%', '-40%'])
  const introOpacity = useTransform(p, [0.05, 0.45], [1, 0])
  const introY = useTransform(p, [0.05, 0.45], [0, -80])
  const introVis = useTransform(p, (v) => (v > 0.46 ? 'hidden' : 'visible'))
  const lateOpacity = useTransform(p, [0.25, 0.7], [0, 1])
  const lateY = useTransform(p, [0.25, 0.7], [60, 0])
  // Keeps the lower content riding just under the clipped edge.
  const belowY = useTransform(p, (v) => `${(initialHeight - end) * (1 - v)}svh`)
  const lateVis = useTransform(p, (v) => (v < 0.26 ? 'hidden' : 'visible'))

  if (reduced || !roomy) {
    return (
      <>
        <section className="hero-static">
          <img className="hero-img" src={image} alt="" />
          <div className="hero-shade" />
          <div className="hero-intro">{intro}</div>
        </section>
        <div className="hero-below-static">{below}</div>
      </>
    )
  }

  return (
    <section ref={ref} className="hero-track" style={{ height: `calc(100svh + ${scrollDistance}px)` }}>
      <div className="hero-stage">
        <motion.div className="hero-bg" style={{ clipPath }}>
          <motion.img className="hero-img" src={image} alt="" style={{ scale, y: imageY }} />
          <div className="hero-shade" />
        </motion.div>
        <motion.div className="hero-intro" style={{ opacity: introOpacity, y: introY, visibility: introVis }}>{intro}</motion.div>
        <motion.div className="hero-outro" style={{ height: `${end}svh`, opacity: lateOpacity, y: lateY, visibility: lateVis }}>{outro}</motion.div>
        <motion.div className="hero-below" style={{ top: `${end}svh`, opacity: lateOpacity, y: belowY, visibility: lateVis }}>{below}</motion.div>
      </div>
    </section>
  )
}
