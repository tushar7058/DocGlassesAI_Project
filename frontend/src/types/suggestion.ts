export interface SuggestionRecord {
  suggestion_id: string;
  encounter_id?: string;
  kind: 'follow_up_question';
  text: string;
  evidence_ids: string[];
  created_at?: string;
  status?: 'pending' | 'reviewed' | 'dismissed';
  provider?: string;
  disclaimer: string;
}
