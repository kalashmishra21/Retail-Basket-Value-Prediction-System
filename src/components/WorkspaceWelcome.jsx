import { Link } from 'react-router-dom'
import BasketScene from './BasketScene'

export default function WorkspaceWelcome() {
  return (
    <section className="workspace-welcome" aria-labelledby="workspace-welcome-title">
      <div className="workspace-welcome-copy">
        <p className="workspace-eyebrow">Your retail workspace</p>
        <h2 id="workspace-welcome-title">A clearer view of every basket.</h2>
        <p>Bring your transaction data together. Estimate basket values, inspect results and track model performance.</p>
        <Link to="/upload" className="workspace-upload-link">Upload a dataset <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M7 17 17 7M7 7h10v10" /></svg></Link>
      </div>
      <BasketScene />
    </section>
  )
}
