
import { Navbar } from './pages/navbar'
import ScrollBackground from './components/ScrollBackground'
import heroImg from './assets/hero.png'
import './App.css'

function App() {
  return (
    <>
      <ScrollBackground
        image={heroImg}
        initialHeight={100}
        finalHeight={50}
      >
        <Navbar />
      </ScrollBackground>

      <section className="next-section">
        <h1>Explore Our Services</h1>
        <p>Your content goes here.</p>
      </section>
    </>
  )
}

export default App
