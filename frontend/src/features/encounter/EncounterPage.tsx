import { useCallback, useEffect, useRef, useState } from 'react';
import { CameraPanel } from '../../components/CameraPanel';
import { GoogleSignInButton } from '../../components/GoogleSignInButton';
import { NoteEditor } from '../../components/NoteEditor';
import { ObservationPanel } from '../../components/ObservationPanel';
import { StatusBar } from '../../components/StatusBar';
import { SuggestionPanel } from '../../components/SuggestionPanel';
import { TranscriptPanel } from '../../components/TranscriptPanel';
import { useAudioCapture } from '../../hooks/useAudioCapture';
import {
  fetchAuthConfig,
  getStoredDoctor,
  signInWithGoogleIdToken,
  signOutDoctor,
} from '../../services/authClient';
import {
  createEncounter,
  endEncounter,
  pauseEncounter,
  resumeEncounter,
  startEncounter,
} from '../../services/encounterClient';
import {
  uploadEncounterDocument,
  uploadEncounterImage,
} from '../../services/mediaClient';
import {
  downloadReportPdf,
  exportNoteMarkdown,
  fetchNote,
  updateNote,
} from '../../services/noteClient';
import { EncounterStreamClient } from '../../services/streamClient';
import { generateSuggestion } from '../../services/suggestionClient';
import type { AuthConfigResponse, DoctorProfile } from '../../types/auth';
import type { Encounter } from '../../types/encounter';
import type { EvidenceRecord, ImageCaptureSource } from '../../types/evidence';
import type { NotePatchPayload, NoteRecord } from '../../types/note';
import type { SuggestionRecord } from '../../types/suggestion';
import type {
  StreamConnectionState,
  StreamServerEvent,
  TranscriptSegment,
} from '../../types/transcript';

type RightTab = 'transcript' | 'observations' | 'suggestions' | 'note';

export function upsertTranscriptSegment(
  prev: TranscriptSegment[],
  incoming: TranscriptSegment
): TranscriptSegment[] {
  const existingIndex = prev.findIndex(
    (item) =>
      item.segment_id === incoming.segment_id ||
      item.sequence === incoming.sequence
  );
  if (existingIndex === -1) {
    return [...prev, incoming];
  }
  const next = [...prev];
  next[existingIndex] = incoming;
  return next;
}

export function EncounterPage() {
  const [encounter, setEncounter] = useState<Encounter | null>(null);
  const [observations, setObservations] = useState<EvidenceRecord[]>([]);
  const [segments, setSegments] = useState<TranscriptSegment[]>([]);
  const [suggestions, setSuggestions] = useState<SuggestionRecord[]>([]);
  const [note, setNote] = useState<NoteRecord | null>(null);
  const [streamState, setStreamState] =
    useState<StreamConnectionState>('disconnected');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isUploadingImage, setIsUploadingImage] = useState(false);
  const [isGeneratingSuggestion, setIsGeneratingSuggestion] = useState(false);
  const [isSavingNote, setIsSavingNote] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<RightTab>('transcript');
  const [patientId, setPatientId] = useState('DEMO-PAT-001');
  const [doctor, setDoctor] = useState<DoctorProfile | null>(() =>
    getStoredDoctor()
  );
  const [authConfig, setAuthConfig] = useState<AuthConfigResponse>({
    auth_required: false,
    google_client_id: import.meta.env.VITE_GOOGLE_CLIENT_ID || null,
  });

  useEffect(() => {
    let active = true;
    void fetchAuthConfig().then((cfg) => {
      if (active) setAuthConfig(cfg);
    });
    return () => {
      active = false;
    };
  }, []);

  const handleGoogleCredential = useCallback(async (idToken: string) => {
    setErrorMessage(null);
    try {
      const session = await signInWithGoogleIdToken(idToken);
      setDoctor(session.doctor);
    } catch (error: unknown) {
      setErrorMessage(
        error instanceof Error ? error.message : 'Google sign-in failed.'
      );
    }
  }, []);

  function handleSignOut() {
    void signOutDoctor();
    setDoctor(null);
  }

  const uploadAbortRef = useRef<AbortController | null>(null);
  const streamClientRef = useRef<EncounterStreamClient | null>(null);

  const encounterId = encounter?.encounter_id ?? null;
  const isEncounterActive = encounter?.status === 'active';

  const handleStreamEvent = useCallback((event: StreamServerEvent) => {
    if (event.type === 'transcript.partial' || event.type === 'transcript.final') {
      setSegments((prev) =>
        upsertTranscriptSegment(prev, {
          segment_id: event.segment_id,
          sequence: event.sequence,
          text: event.text,
          is_final: event.is_final,
          start_ms: event.start_ms,
          end_ms: event.end_ms,
          evidence_id:
            event.type === 'transcript.final' ? event.evidence_id : undefined,
        })
      );
    } else if (event.type === 'suggestion.created') {
      setSuggestions((prev) => {
        if (prev.some((s) => s.suggestion_id === event.suggestion_id)) {
          return prev;
        }
        return [
          {
            suggestion_id: event.suggestion_id,
            kind: event.kind,
            text: event.text,
            evidence_ids: event.evidence_ids,
            disclaimer: event.disclaimer,
          },
          ...prev,
        ];
      });
    } else if (event.type === 'error') {
      setErrorMessage(event.message);
    }
  }, []);

  useEffect(() => {
    if (!encounterId || !isEncounterActive) {
      streamClientRef.current?.close();
      streamClientRef.current = null;
      return;
    }

    const client = new EncounterStreamClient({
      encounterId,
      onEvent: handleStreamEvent,
      onStateChange: setStreamState,
    });
    streamClientRef.current = client;
    client.connect();

    return () => {
      client.close();
      if (streamClientRef.current === client) {
        streamClientRef.current = null;
      }
    };
  }, [encounterId, isEncounterActive, handleStreamEvent]);

  const handleAudioStart = useCallback((encoding: string) => {
    streamClientRef.current?.sendJson({
      type: 'audio.start',
      sample_rate: 16000,
      encoding,
      channels: 1,
    });
  }, []);

  const handleAudioChunk = useCallback(
    (sequence: number, data: string, encoding: string) => {
      streamClientRef.current?.sendJson({
        type: 'audio.chunk',
        sequence,
        timestamp: new Date().toISOString(),
        encoding,
        data,
      });
    },
    []
  );

  const handleAudioStop = useCallback(() => {
    streamClientRef.current?.sendJson({ type: 'audio.stop' });
  }, []);

  const { errorMessage: micPermissionError } = useAudioCapture({
    isActive: isEncounterActive,
    onAudioChunk: handleAudioChunk,
    onAudioStart: handleAudioStart,
    onAudioStop: handleAudioStop,
  });

  useEffect(() => {
    if (!isEncounterActive) {
      uploadAbortRef.current?.abort();
      uploadAbortRef.current = null;
    }
  }, [isEncounterActive]);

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
        setSegments([]);
        setSuggestions([]);
        setNote(null);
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
        patient_id: patientId,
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
    streamClientRef.current?.close();
    streamClientRef.current = null;
    void runAction(async () => {
      const completed = await endEncounter(encounter.encounter_id);
      if (completed.note_id) {
        const draft = await fetchNote(completed.encounter_id);
        setNote(draft);
        setActiveTab('note');
      }
      return completed;
    });
  }

  function handleResetDemo() {
    uploadAbortRef.current?.abort();
    uploadAbortRef.current = null;
    streamClientRef.current?.close();
    streamClientRef.current = null;
    setEncounter(null);
    setObservations([]);
    setSegments([]);
    setSuggestions([]);
    setNote(null);
    setStreamState('disconnected');
    setIsSubmitting(false);
    setIsUploadingImage(false);
    setIsGeneratingSuggestion(false);
    setIsSavingNote(false);
    setErrorMessage(null);
    setActiveTab('transcript');
  }

  async function handleSaveNote(payload: NotePatchPayload) {
    if (!encounter) return;
    setIsSavingNote(true);
    setErrorMessage(null);
    try {
      const updated = await updateNote(encounter.encounter_id, payload);
      setNote(updated);
    } catch (error: unknown) {
      setErrorMessage(
        error instanceof Error ? error.message : 'Failed to save clinical note.'
      );
    } finally {
      setIsSavingNote(false);
    }
  }

  async function handleExportMarkdown() {
    if (!encounter) return;
    setErrorMessage(null);
    try {
      const markdown = await exportNoteMarkdown(encounter.encounter_id);
      const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `encounter-${encounter.encounter_id}.md`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (error: unknown) {
      setErrorMessage(
        error instanceof Error ? error.message : 'Failed to export Markdown.'
      );
    }
  }

  async function handleDownloadPdf() {
    if (!encounter) return;
    setErrorMessage(null);
    try {
      const pdfBlob = await downloadReportPdf(encounter.encounter_id);
      const url = URL.createObjectURL(pdfBlob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `consultation-report-${encounter.patient_id ?? 'DEMO'}.pdf`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (error: unknown) {
      setErrorMessage(
        error instanceof Error ? error.message : 'Failed to download PDF report.'
      );
    }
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

  async function handleSubmitDocument(file: Blob, filename: string) {
    if (!encounter) return;
    uploadAbortRef.current?.abort();
    const controller = new AbortController();
    uploadAbortRef.current = controller;

    setIsUploadingImage(true);
    setErrorMessage(null);
    try {
      const evidence = await uploadEncounterDocument(
        encounter.encounter_id,
        file,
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
        error instanceof Error ? error.message : 'Document upload failed.';
      setErrorMessage(message);
      throw error;
    } finally {
      if (uploadAbortRef.current === controller) {
        uploadAbortRef.current = null;
      }
      setIsUploadingImage(false);
    }
  }

  function handleGenerateSuggestion() {
    if (!encounter) return;
    setIsGeneratingSuggestion(true);
    setErrorMessage(null);
    void generateSuggestion(encounter.encounter_id)
      .then((created) => {
        if (!created) return;
        setSuggestions((prev) =>
          prev.some((s) => s.suggestion_id === created.suggestion_id)
            ? prev
            : [created, ...prev]
        );
      })
      .catch((error: unknown) => {
        const message =
          error instanceof Error
            ? error.message
            : 'Failed to generate suggestion.';
        setErrorMessage(message);
      })
      .finally(() => {
        setIsGeneratingSuggestion(false);
      });
  }

  const statusLabel = encounter ? encounter.status : 'idle';
  const canResetDemo = Boolean(
    encounter ||
      observations.length > 0 ||
      segments.length > 0 ||
      suggestions.length > 0 ||
      note ||
      errorMessage
  );

  const startDisabledReason =
    authConfig.auth_required && !doctor
      ? 'Sign in with Google to start a visit'
      : null;

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-header__title-group">
          <h1>DocLens AI</h1>
          <p className="app-header__subtitle">
            Encounter status: <strong>{statusLabel}</strong>
            {encounter ? ` · Patient: ${encounter.patient_id ?? patientId}` : ''}
            {encounter ? ` · ID: ${encounter.encounter_id}` : ''}
            {encounter?.email_delivery_status &&
            encounter.email_delivery_status !== 'not_requested'
              ? ` · Report Email: ${encounter.email_delivery_status} (${encounter.doctor_email})`
              : ''}
          </p>
        </div>
        <div className="app-header__auth">
          {doctor ? (
            <div className="doctor-badge">
              <span>
                Dr. {doctor.name} ({doctor.email})
              </span>
              <button type="button" className="btn" onClick={handleSignOut}>
                Sign out
              </button>
            </div>
          ) : (
            <GoogleSignInButton
              clientId={authConfig.google_client_id}
              onCredential={(tok) => {
                void handleGoogleCredential(tok);
              }}
            />
          )}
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
          onSubmitDocument={handleSubmitDocument}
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
              <TranscriptPanel
                segments={segments}
                micPermissionError={micPermissionError}
                streamState={streamState}
              />
            )}
            {activeTab === 'observations' && (
              <ObservationPanel observations={observations} />
            )}
            {activeTab === 'suggestions' && (
              <SuggestionPanel
                suggestions={suggestions}
                isEncounterActive={isEncounterActive}
                isGenerating={isGeneratingSuggestion}
                onGenerateSuggestion={handleGenerateSuggestion}
              />
            )}
            {activeTab === 'note' && (
              <NoteEditor
                note={note}
                isSaving={isSavingNote}
                onSaveNote={handleSaveNote}
                onExportMarkdown={handleExportMarkdown}
                onDownloadPdf={handleDownloadPdf}
              />
            )}
          </div>
        </section>
      </main>

      <StatusBar
        status={encounter?.status ?? null}
        isSubmitting={isSubmitting}
        canReset={canResetDemo}
        patientId={patientId}
        onPatientIdChange={setPatientId}
        startDisabledReason={startDisabledReason}
        onStartVisit={handleStartVisit}
        onPauseVisit={handlePauseVisit}
        onResumeVisit={handleResumeVisit}
        onEndVisit={handleEndVisit}
        onResetDemo={handleResetDemo}
      />
    </div>
  );
}
