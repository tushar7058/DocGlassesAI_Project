export interface NoteSections {
  chief_complaint: string | null;
  history_of_present_illness: string | null;
  reported_symptoms: string[];
  visual_observations: string[];
  document_findings: string[];
  assessment: string | null;
  plan: string | null;
  missing_information: string[];
}

export interface NoteRecord {
  note_id: string;
  encounter_id: string;
  status: 'draft' | 'reviewed';
  sections: NoteSections;
  evidence_map: Record<string, string[]>;
  reviewed_by_clinician: boolean;
  provider: string;
  disclaimer: string;
  created_at: string;
  updated_at: string;
}

export interface NotePatchPayload {
  note?: Partial<NoteSections>;
  review_status?: 'draft' | 'reviewed';
}
