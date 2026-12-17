import { HealthIndicator } from './components/HealthIndicator';
import './App.css';

export function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header__title-group">
          <h1>DocLens AI</h1>
          <p className="app-header__subtitle">
            Local-first smart-glasses clinical consultation simulator
          </p>
        </div>
        <div className="safety-banner" role="note">
          Demo only — use synthetic data. Not for diagnosis or treatment.
        </div>
      </header>

      <main className="app-main">
        <section className="status-card">
          <h2>System Status</h2>
          <p className="status-card__description">
            Milestone 0 environment check. Camera, microphone, and AI model providers are not
            enabled yet.
          </p>
          <HealthIndicator />
        </section>
      </main>
    </div>
  );
}

export default App;
