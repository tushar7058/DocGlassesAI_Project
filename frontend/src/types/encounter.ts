export type EncounterStatus =
  | 'created'
  | 'active'
  | 'paused'
  | 'finalizing'
  | 'completed'
  | 'failed';

export type EmailDeliveryStatus =
  | 'not_requested'
  | 'queued'
  | 'sent'
  | 'failed';

export interface Encounter {
  encounter_id: string;
  status: EncounterStatus;
  mode: string;
  locale: string;
  patient_id?: string;
  doctor_email?: string | null;
  doctor_name?: string | null;
  email_delivery_status?: EmailDeliveryStatus;
  created_at: string;
  ended_at: string | null;
  note_id?: string | null;
}

export interface EncounterCreateInput {
  mode?: string;
  locale?: string;
  patient_id?: string;
}

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
  };
}
