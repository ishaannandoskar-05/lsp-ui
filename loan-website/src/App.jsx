
import { useEffect, useRef } from 'react'
import { Navbar } from './pages/navbar'
import ScrollBackground from './components/ScrollBackground'
import './App.css'

function App() {
  const servicesRef = useRef(null)

  useEffect(() => {
    const section = servicesRef.current
    if (!section) return

    let frameId = 0

    const update = () => {
      frameId = 0

      const progress = Math.min(
        Math.max(-section.getBoundingClientRect().top / window.innerHeight, 0),
        1
      )

      const height = window.innerHeight * (1 - progress * 0.5)
      section.style.height = `${height}px`
    }

    const onScroll = () => {
      if (!frameId) {
        frameId = requestAnimationFrame(update)
      }
    }

    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('resize', onScroll)
    update()

    return () => {
      window.removeEventListener('scroll', onScroll)
      window.removeEventListener('resize', onScroll)
      if (frameId) cancelAnimationFrame(frameId)
    }
  }, [])

  return (
    <>
      <ScrollBackground
        image="/logo.png"
        initialHeight={100}
        finalHeight={50}
      >
        <Navbar />
      </ScrollBackground>

      <section ref={servicesRef} className="next-section">
        <h1>Explore Our Services</h1>
        <p>Your content goes here.</p>
      </section>

      {/* Footer */}
      <footer className="footer">
        <div className="footer-content">

          <div className="footer-brand">
            <h2>LSP</h2>
            <p>Your trusted lending platform.</p>
          </div>

          <div className="footer-links">
            <h3>Quick Links</h3>
            <p>Home</p>
            <p>Services</p>
            <p>About Us</p>
            <p>Contact</p>
          </div>

          <div className="footer-links">
            <h3>Legal</h3>
            <p>Privacy Policy</p>
            <p>Terms & Conditions</p>
            <p>Disclaimer</p>
          </div>

        </div>

        <div className="footer-bottom">
          <p>© 2026 LSP. All Rights Reserved.</p>
        </div>
      </footer>
    </>
  )
}

export default App
