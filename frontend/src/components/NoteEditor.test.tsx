import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { NoteEditor } from './NoteEditor';
import type { NoteRecord } from '../types/note';

function makeNote(): NoteRecord {
  return {
    note_id: 'note-1',
    encounter_id: 'enc-1',
    status: 'draft',
    sections: {
      chief_complaint: 'Patient reports: Itchy forearm.',
      history_of_present_illness: 'Patient reports: Itchy forearm.',
      reported_symptoms: ['Patient reports: Itchy forearm.'],
      visual_observations: ['Image model describes: Visible redness.'],
      document_findings: [],
      assessment: null,
      plan: null,
      missing_information: ['Vital signs: not_provided'],
    },
    evidence_map: { reported_symptoms: ['ev-1'] },
    reviewed_by_clinician: false,
    provider: 'mock',
    disclaimer: 'Clinical note draft — review and edit before use.',
    created_at: '2026-01-01T10:05:00Z',
    updated_at: '2026-01-01T10:05:00Z',
  };
}

describe('NoteEditor', () => {
  it('renders placeholder before visit ends', () => {
    render(
      <NoteEditor
        note={null}
        isSaving={false}
        onSaveNote={vi.fn()}
        onExportMarkdown={vi.fn()}
      />
    );
    expect(
      screen.getByText(/End the synthetic visit to generate an editable clinical note draft/i)
    ).toBeInTheDocument();
  });

  it('allows editing, marking reviewed, saving, and exporting Markdown', async () => {
    const onSaveNote = vi.fn().mockResolvedValue(undefined);
    const onExportMarkdown = vi.fn().mockResolvedValue(undefined);

    render(
      <NoteEditor
        note={makeNote()}
        isSaving={false}
        onSaveNote={onSaveNote}
        onExportMarkdown={onExportMarkdown}
      />
    );

    expect(
      screen.getByText('Clinical note draft — review and edit before use.')
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Chief Complaint'), {
      target: { value: 'Forearm pruritus for 3 days' },
    });
    fireEvent.click(screen.getByLabelText('Mark as reviewed by clinician'));
    fireEvent.click(screen.getByRole('button', { name: 'Save Draft' }));

    await waitFor(() => {
      expect(onSaveNote).toHaveBeenCalledWith({
        note: {
          chief_complaint: 'Forearm pruritus for 3 days',
          history_of_present_illness: 'Patient reports: Itchy forearm.',
          assessment: null,
          plan: null,
        },
        review_status: 'reviewed',
      });
    });

    fireEvent.click(screen.getByRole('button', { name: 'Export Markdown' }));
    expect(onExportMarkdown).toHaveBeenCalledTimes(1);
  });

  it('allows downloading PDF report when handler is provided', () => {
    const onDownloadPdf = vi.fn().mockResolvedValue(undefined);
    render(
      <NoteEditor
        note={makeNote()}
        isSaving={false}
        onSaveNote={vi.fn()}
        onExportMarkdown={vi.fn()}
        onDownloadPdf={onDownloadPdf}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: 'Download PDF' }));
    expect(onDownloadPdf).toHaveBeenCalledTimes(1);
  });
});
