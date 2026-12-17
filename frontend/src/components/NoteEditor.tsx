import { useEffect, useState } from 'react';
import type { NotePatchPayload, NoteRecord } from '../types/note';

interface NoteEditorProps {
  note: NoteRecord | null;
  isSaving: boolean;
  onSaveNote: (payload: NotePatchPayload) => Promise<void>;
  onExportMarkdown: () => Promise<void>;
  onDownloadPdf?: () => Promise<void>;
}

export function NoteEditor({
  note,
  isSaving,
  onSaveNote,
  onExportMarkdown,
  onDownloadPdf,
}: NoteEditorProps) {
  const [chiefComplaint, setChiefComplaint] = useState('');
  const [hpi, setHpi] = useState('');
  const [assessment, setAssessment] = useState('');
  const [plan, setPlan] = useState('');
  const [reviewed, setReviewed] = useState(false);

  useEffect(() => {
    if (!note) return;
    setChiefComplaint(note.sections.chief_complaint ?? '');
    setHpi(note.sections.history_of_present_illness ?? '');
    setAssessment(note.sections.assessment ?? '');
    setPlan(note.sections.plan ?? '');
    setReviewed(note.reviewed_by_clinician);
  }, [note]);

  if (!note) {
    return (
      <div className="panel__placeholder">
        <p>
          End the synthetic visit to generate an editable clinical note draft from
          the gathered evidence.
        </p>
      </div>
    );
  }

  function handleSave() {
    void onSaveNote({
      note: {
        chief_complaint: chiefComplaint.trim() || null,
        history_of_present_illness: hpi.trim() || null,
        assessment: assessment.trim() || null,
        plan: plan.trim() || null,
      },
      review_status: reviewed ? 'reviewed' : 'draft',
    });
  }

  return (
    <div className="note-editor" aria-label="Clinical note draft editor">
      <div className="note-editor__banner" role="note">
        {note.disclaimer || 'Clinical note draft — review and edit before use.'}
      </div>

      <div className="note-editor__meta">
        <span>
          Status: <strong>{note.status}</strong>
        </span>
        <span>
          Note ID: <code>{note.note_id}</code>
        </span>
      </div>

      <label className="note-field">
        <span>Chief Complaint</span>
        <input
          type="text"
          value={chiefComplaint}
          onChange={(e) => setChiefComplaint(e.target.value)}
          placeholder="Not provided"
        />
      </label>

      <label className="note-field">
        <span>History of Present Illness</span>
        <textarea
          rows={3}
          value={hpi}
          onChange={(e) => setHpi(e.target.value)}
          placeholder="Not provided"
        />
      </label>

      <div className="note-readonly">
        <strong>Attributed Evidence</strong>
        <ul>
          {note.sections.reported_symptoms.map((s, idx) => (
            <li key={`sym-${idx}`}>{s}</li>
          ))}
          {note.sections.visual_observations.map((v, idx) => (
            <li key={`vis-${idx}`}>{v}</li>
          ))}
          {note.sections.document_findings.map((d, idx) => (
            <li key={`doc-${idx}`}>{d}</li>
          ))}
          {note.sections.reported_symptoms.length === 0 &&
            note.sections.visual_observations.length === 0 &&
            note.sections.document_findings.length === 0 && (
              <li>No captured evidence items.</li>
            )}
        </ul>
      </div>

      <label className="note-field">
        <span>Clinician Assessment (optional)</span>
        <textarea
          rows={2}
          value={assessment}
          onChange={(e) => setAssessment(e.target.value)}
          placeholder="Not provided (AI does not infer diagnosis)"
        />
      </label>

      <label className="note-field">
        <span>Clinician Plan (optional)</span>
        <textarea
          rows={2}
          value={plan}
          onChange={(e) => setPlan(e.target.value)}
          placeholder="Not provided (AI does not recommend treatment)"
        />
      </label>

      <div className="note-readonly">
        <strong>Missing Information</strong>
        <ul>
          {note.sections.missing_information.map((m, idx) => (
            <li key={`miss-${idx}`}>{m}</li>
          ))}
        </ul>
      </div>

      <label className="note-review-check">
        <input
          type="checkbox"
          checked={reviewed}
          onChange={(e) => setReviewed(e.target.checked)}
        />
        <span>Mark as reviewed by clinician</span>
      </label>

      <div className="note-editor__actions">
        <button
          type="button"
          className="btn btn--primary"
          disabled={isSaving}
          onClick={handleSave}
        >
          {isSaving ? 'Saving...' : 'Save Draft'}
        </button>
        <button
          type="button"
          className="btn"
          onClick={() => {
            void onExportMarkdown();
          }}
        >
          Export Markdown
        </button>
        {onDownloadPdf && (
          <button
            type="button"
            className="btn"
            onClick={() => {
              void onDownloadPdf();
            }}
          >
            Download PDF
          </button>
        )}
      </div>
    </div>
  );
}
