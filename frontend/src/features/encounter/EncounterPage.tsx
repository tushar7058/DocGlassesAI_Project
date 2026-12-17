import { useEffect, useRef, useState } from 'react';
import { CameraPanel } from '../../components/CameraPanel';
import { ObservationPanel } from '../../components/ObservationPanel';
import { StatusBar } from '../../components/StatusBar';
import {
  createEncounter,
  endEncounter,
  pauseEncounter,
  resumeEncounter,
  startEncounter,
} from '../../services/encounterClient';
import { uploadEncounterImage } from '../../services/mediaClient';
import type { Encounter } from '../../types/encounter';
import type { EvidenceRecord, ImageCaptureSource } from '../../types/evidence';

type RightTab = 'transcript' | 'observations' | 'suggestions' | 'note';

export function EncounterPage() {
  const [encounter, setEncounter] = useState<Encounter | null>(null);
  const [observations, setObservations] = useState<EvidenceRecord[]>([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isUploadingImage, setIsUploadingImage] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<RightTab>('transcript');
  const uploadAbortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (encounter?.status !== 'active') {
      uploadAbortRef.current?.abort();
      uploadAbortRef.current = null;
    }
  }, [encounter?.status]);

  useEffect(() => {
    return () => {
      uploadAbortRef.current?.abort();
    };
  }, []);

  async function runAction(
    action: () => Promise<Encounter>,
    resetEvidence = false
  ) {
    setIsSubmitting(true);
    setErrorMessage(null);
    try {
      const updated = await action();
      setEncounter(updated);
      if (resetEvidence) {
        setObservations([]);
      }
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
    }, true);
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

  async function handleSubmitImage(
    blob: Blob,
    source: ImageCaptureSource,
    filename: string
  ) {
    if (!encounter) return;
    uploadAbortRef.current?.abort();
    const controller = new AbortController();
    uploadAbortRef.current = controller;

    setIsUploadingImage(true);
    setErrorMessage(null);
    try {
      const evidence = await uploadEncounterImage(
        encounter.encounter_id,
        blob,
        source,
        filename,
        controller.signal
      );
      setObservations((prev) => [evidence, ...prev]);
      setActiveTab('observations');
    } catch (error: unknown) {
      if (controller.signal.aborted) {
        return;
      }
      const message =
        error instanceof Error ? error.message : 'Image upload failed.';
      setErrorMessage(message);
      throw error;
    } finally {
      if (uploadAbortRef.current === controller) {
        uploadAbortRef.current = null;
      }
      setIsUploadingImage(false);
    }
  }

  const statusLabel = encounter ? encounter.status : 'idle';
  const isEncounterActive = encounter?.status === 'active';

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
        <CameraPanel
          isEncounterActive={isEncounterActive}
          isUploading={isUploadingImage}
          onSubmitImage={handleSubmitImage}
        />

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
                  {tab === 'observations' && observations.length > 0
                    ? `Observations (${observations.length})`
                    : tab.charAt(0).toUpperCase() + tab.slice(1)}
                </button>
              )
            )}
          </div>

          <div className="panel__body" role="tabpanel">
            {activeTab === 'transcript' && (
              <div className="panel__placeholder">
                <p>Live speech transcription will appear here in Milestone 3.</p>
              </div>
            )}
            {activeTab === 'observations' && (
              <ObservationPanel observations={observations} />
            )}
            {activeTab === 'suggestions' && (
              <div className="panel__placeholder">
                <p>
                  Evidence-grounded follow-up questions will appear here in Milestone 4.
                </p>
              </div>
            )}
            {activeTab === 'note' && (
              <div className="panel__placeholder">
                <p>
                  Editable clinical note draft will appear here in Milestone 6.
                </p>
              </div>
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
