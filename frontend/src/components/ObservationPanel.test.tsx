import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ObservationPanel } from './ObservationPanel';
import type { EvidenceRecord } from '../types/evidence';

describe('ObservationPanel', () => {
  it('renders empty state when no observations exist', () => {
    render(<ObservationPanel observations={[]} />);
    expect(
      screen.getByText(/No visual or document observations yet/i)
    ).toBeInTheDocument();
  });

  it('renders observation description, source asset ID, and non-diagnostic disclaimer', () => {
    const records: EvidenceRecord[] = [
      {
        evidence_id: 'ev-1',
        encounter_id: 'enc-1',
        source_type: 'image',
        captured_at: '2026-01-01T10:02:00Z',
        content: {
          source: 'webcam_capture',
          mime_type: 'image/jpeg',
          description: '[Mock observation] Neutral visible description.',
          limitations: 'Image description only; not a diagnosis.',
        },
        provider: 'mock-vision',
        model_version: 'mock-v0',
        confidence: null,
        source_asset_id: 'asset-123',
        review_status: 'unreviewed',
      },
    ];

    render(<ObservationPanel observations={records} />);

    expect(
      screen.getByText('[Mock observation] Neutral visible description.')
    ).toBeInTheDocument();
    expect(screen.getByText('asset-123')).toBeInTheDocument();
    expect(
      screen.getByText('Image description only; not a diagnosis.')
    ).toBeInTheDocument();
  });

  it('renders document_ocr card with extracted text, page count, and unverified OCR notice', () => {
    const records: EvidenceRecord[] = [
      {
        evidence_id: 'ev-doc-1',
        encounter_id: 'enc-1',
        source_type: 'document_ocr',
        captured_at: '2026-01-01T10:03:00Z',
        content: {
          mime_type: 'application/pdf',
          text: '[Page 1] Synthetic Lab Report: WBC 6.2',
          pages: 1,
          review_required: true,
          notice: 'OCR text may contain errors; verify against source document.',
        },
        provider: 'pymupdf',
        model_version: '2.2',
        confidence: null,
        source_asset_id: 'doc-asset-456',
        review_status: 'unreviewed',
      },
    ];

    render(<ObservationPanel observations={records} />);

    expect(
      screen.getByText('[Page 1] Synthetic Lab Report: WBC 6.2')
    ).toBeInTheDocument();
    expect(screen.getByText('doc-asset-456')).toBeInTheDocument();
    expect(
      screen.getByText('OCR text may contain errors; verify against source document.')
    ).toBeInTheDocument();
  });
});
