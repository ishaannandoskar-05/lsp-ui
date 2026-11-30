import { useState } from 'react'
import heroImg from './assets/hero.png'
import reactLogo from './assets/react.svg'
import viteLogo from './assets/vite.svg'
import { Navbar } from './pages/navbar'
import ScrollBackground from "./components/ScrollBackground";
import './App.css'

function App() {
  const [count, setCount] = useState(0)

  return (
    <>
      <Navbar />
      <ScrollBackground
        image="/hero-bg.jpg"
        initialHeight={100}
        finalHeight={45}
        scrollDistance={900}
        minHeight={40}
      />

      <section className="next-section">
        <h1>Explore Our Services</h1>
        <p>Your content goes here.</p>
      </section>
    </>
  )
}

export default App
