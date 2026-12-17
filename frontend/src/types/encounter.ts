export type EncounterStatus =
  | 'created'
  | 'active'
  | 'paused'
  | 'finalizing'
  | 'completed'
  | 'failed';

export interface Encounter {
  encounter_id: string;
  status: EncounterStatus;
  mode: string;
  locale: string;
  created_at: string;
  ended_at: string | null;
  note_id?: string | null;
}

export interface EncounterCreateInput {
  mode?: string;
  locale?: string;
}

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
  };
}
