export type ImageCaptureSource = 'webcam_capture' | 'user_upload';

export type EvidenceSourceType =
  | 'audio_transcript'
  | 'image'
  | 'document_ocr'
  | 'clinician_note';

export type ReviewStatus = 'unreviewed' | 'reviewed' | 'rejected';

export interface ImageEvidenceContent {
  source: ImageCaptureSource;
  mime_type: string;
  description: string;
  limitations: string;
}

export interface EvidenceRecord {
  evidence_id: string;
  encounter_id: string;
  source_type: EvidenceSourceType;
  captured_at: string;
  content: ImageEvidenceContent;
  provider: string;
  model_version: string | null;
  confidence: number | null;
  source_asset_id: string | null;
  review_status: ReviewStatus;
}
