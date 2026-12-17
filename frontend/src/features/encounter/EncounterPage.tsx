import { useState } from 'react';
import { StatusBar } from '../../components/StatusBar';
import {
  createEncounter,
  endEncounter,
  pauseEncounter,
  resumeEncounter,
  startEncounter,
} from '../../services/encounterClient';
import type { Encounter } from '../../types/encounter';

type RightTab = 'transcript' | 'observations' | 'suggestions' | 'note';

export function EncounterPage() {
  const [encounter, setEncounter] = useState<Encounter | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<RightTab>('transcript');

  async function runAction(action: () => Promise<Encounter>) {
    setIsSubmitting(true);
    setErrorMessage(null);
    try {
      const updated = await action();
      setEncounter(updated);
    } catch (error: unknown) {
      const message =
        error instanceof Error ? error.message : 'Unexpected encounter API error.';
      setErrorMessage(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleStartVisit() {
    void runAction(async () => {
      const created = await createEncounter({
        mode: 'synthetic_demo',
        locale: 'en-IN',
      });
      return startEncounter(created.encounter_id);
    });
  }

  function handlePauseVisit() {
    if (!encounter) return;
    void runAction(() => pauseEncounter(encounter.encounter_id));
  }

  function handleResumeVisit() {
    if (!encounter) return;
    void runAction(() => resumeEncounter(encounter.encounter_id));
  }

  function handleEndVisit() {
    if (!encounter) return;
    void runAction(() => endEncounter(encounter.encounter_id));
  }

  const statusLabel = encounter ? encounter.status : 'idle';

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header__title-group">
          <h1>DocLens AI</h1>
          <p className="app-header__subtitle">
            Encounter status: <strong>{statusLabel}</strong>
            {encounter ? ` · ID: ${encounter.encounter_id}` : ''}
          </p>
        </div>
        <div className="safety-banner" role="note">
          Demo only — use synthetic data. Not for diagnosis or treatment.
        </div>
      </header>

      {errorMessage && (
        <div className="error-banner" role="alert">
          <span>{errorMessage}</span>
          <button
            type="button"
            className="error-banner__dismiss"
            onClick={() => setErrorMessage(null)}
          >
            Dismiss
          </button>
        </div>
      )}

      <main className="encounter-grid">
        <section className="panel" aria-label="Visual capture panel">
          <h2>Glasses Camera Preview</h2>
          <div className="panel__placeholder">
            <p>
              Camera preview and still-frame capture will be enabled in Milestone 2.
            </p>
            <p className="panel__meta">
              Use synthetic images and sample documents only.
            </p>
          </div>
        </section>

        <section className="panel" aria-label="Consultation context panel">
          <div className="tabs" role="tablist" aria-label="Encounter sections">
            {(['transcript', 'observations', 'suggestions', 'note'] as const).map(
              (tab) => (
                <button
                  key={tab}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === tab}
                  className={`tab ${activeTab === tab ? 'tab--active' : ''}`}
                  onClick={() => setActiveTab(tab)}
                >
                  {tab.charAt(0).toUpperCase() + tab.slice(1)}
                </button>
              )
            )}
          </div>

          <div className="panel__placeholder" role="tabpanel">
            {activeTab === 'transcript' && (
              <p>Live speech transcription will appear here in Milestone 3.</p>
            )}
            {activeTab === 'observations' && (
              <p>Visual and OCR observations will appear here in Milestones 2 &amp; 5.</p>
            )}
            {activeTab === 'suggestions' && (
              <p>
                Evidence-grounded follow-up questions will appear here in Milestone 4.
              </p>
            )}
            {activeTab === 'note' && (
              <p>
                Editable clinical note draft will appear here in Milestone 6.
              </p>
            )}
          </div>
        </section>
      </main>

      <StatusBar
        status={encounter?.status ?? null}
        isSubmitting={isSubmitting}
        onStartVisit={handleStartVisit}
        onPauseVisit={handlePauseVisit}
        onResumeVisit={handleResumeVisit}
        onEndVisit={handleEndVisit}
      />
    </div>
  );
}
