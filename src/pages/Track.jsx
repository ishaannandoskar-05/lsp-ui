import { Link } from 'react-router-dom'
import { listApplications } from '../lib/store'
export default function Track() {
  const apps = listApplications()
  return (
    <section className="page wrap narrow"><h1>Application tracking</h1>
      <p className="fine">Demo view: shows applications recorded in this browser. Live status needs a backend.</p>
      {!apps.length ? <><p>No applications yet.</p><Link to="/apply" className="btn primary">Start an application</Link></> :
        apps.map((a) => <article key={a.ref} className="track"><h2>{a.loan}</h2>
          <dl className="review"><div><dt>Reference</dt><dd>{a.ref}</dd></div><div><dt>Submitted</dt><dd>{new Date(a.date).toLocaleDateString('en-IN', { dateStyle: 'medium' })}</dd></div><div><dt>Partner institution</dt><dd>Not assigned</dd></div></dl>
          <ol className="progress"><li className="on"><span>Recorded</span></li><li><span>Forwarded</span></li><li><span>Under review</span></li><li><span>Update</span></li></ol></article>)}
    </section>
  )
}
