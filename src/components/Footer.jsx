import { Link } from 'react-router-dom'
import { LOANS } from '../lib/data'
export default function Footer() {
  return (
    <footer className="footer">
      <div className="wrap cols">
        <div><Link to="/" className="brand"><img src="/logo.svg" alt="" width="34" height="34" />LoanEase</Link><p>A loan aggregation platform. Lending decisions are made by partner institutions.</p></div>
        <div><h3>Quick links</h3><Link to="/about">About</Link><Link to="/partners">Partner Banks</Link><Link to="/track">Track application</Link><Link to="/contact">Contact</Link></div>
        <div><h3>Loans</h3>{LOANS.map((l) => <Link key={l.id} to={`/apply?loan=${l.id}`}>{l.name}</Link>)}</div>
        <div><h3>Contact</h3><p>support@loanease.example<br />Phone: to be added<br />Address: to be added</p><p>Social links: to be added</p></div>
      </div>
      <div className="wrap legal"><p>Disclaimer: LoanEase is not a lender and does not guarantee approval, rates or disbursal.</p><p><Link to="/privacy">Privacy Policy</Link><Link to="/terms">Terms and Conditions</Link></p></div>
    </footer>
  )
}
