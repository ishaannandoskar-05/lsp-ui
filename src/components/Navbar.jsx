import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'

const LINKS = [['/', 'Home'], ['/loans', 'Loans'], ['/about', 'About'], ['/partners', 'Partner Banks'], ['/#faqs', 'FAQs'], ['/contact', 'Contact']]

export default function Navbar() {
  const [open, setOpen] = useState(false)
  const { pathname, hash, key } = useLocation()
  useEffect(() => setOpen(false), [key])
  useEffect(() => {
    const esc = (e) => e.key === 'Escape' && setOpen(false)
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [])

  return (
    <header className="navbar">
      <Link to="/" className="brand"><img src="/logo.svg" alt="" width="34" height="34" />LoanEase</Link>
      <button className="menu-btn" aria-expanded={open} aria-controls="menu" onClick={() => setOpen(!open)}>{open ? 'Close' : 'Menu'}</button>
      <div id="menu" className={`menu ${open ? 'open' : ''}`}>
        <nav aria-label="Main">
          {LINKS.map(([to, label]) => to.includes('#')
            ? <Link key={to} to={to} className={`nav-link ${pathname === '/' && hash === '#faqs' ? 'active' : ''}`}>{label}</Link>
            : <NavLink key={to} to={to} end className={({ isActive }) => `nav-link ${isActive && !(to === '/' && hash) ? 'active' : ''}`}>{label}</NavLink>)}
        </nav>
        <div className="actions">
          <Link to="/login" className="btn ghost">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><circle cx="12" cy="8" r="4" /><path d="M4 21c1-4 4-6 8-6s7 2 8 6" /></svg>
            Login
          </Link>
          <Link to="/apply" className="btn primary">Apply Now</Link>
        </div>
      </div>
    </header>
  )
}
