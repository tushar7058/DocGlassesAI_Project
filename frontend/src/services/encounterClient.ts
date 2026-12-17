import { getAuthHeaders } from './authClient';
import { getApiBaseUrl } from './healthClient';
import type {
  ApiErrorEnvelope,
  Encounter,
  EncounterCreateInput,
} from '../types/encounter';

export class EncounterApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(message: string, code = 'API_ERROR', status = 0) {
    super(message);
    this.name = 'EncounterApiError';
    this.code = code;
    this.status = status;
  }
}

async function requestJson<T>(path: string, init: RequestInit): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      ...getAuthHeaders(),
      ...(init.headers ?? {}),
    },
  });

  if (!response.ok) {
    let code = 'HTTP_ERROR';
    let message = `Request failed with status ${response.status}`;

    try {
      const payload = (await response.json()) as Partial<ApiErrorEnvelope>;
      if (payload.error?.message) {
        message = payload.error.message;
      }
      if (payload.error?.code) {
        code = payload.error.code;
      }
    } catch {
      // Fall back to HTTP status message if error body is not JSON.
    }

    throw new EncounterApiError(message, code, response.status);
  }

  return (await response.json()) as T;
}

export function createEncounter(input: EncounterCreateInput = {}): Promise<Encounter> {
  return requestJson<Encounter>('/api/v1/encounters', {
    method: 'POST',
    body: JSON.stringify({
      mode: input.mode ?? 'synthetic_demo',
      locale: input.locale ?? 'en-IN',
      patient_id: input.patient_id?.trim() || 'DEMO-PAT-001',
    }),
  });
}

export function getEncounter(encounterId: string): Promise<Encounter> {
  return requestJson<Encounter>(`/api/v1/encounters/${encounterId}`, {
    method: 'GET',
  });
}

export function startEncounter(encounterId: string): Promise<Encounter> {
  return requestJson<Encounter>(`/api/v1/encounters/${encounterId}/start`, {
    method: 'POST',
  });
}

export function pauseEncounter(encounterId: string): Promise<Encounter> {
  return requestJson<Encounter>(`/api/v1/encounters/${encounterId}/pause`, {
    method: 'POST',
  });
}

export function resumeEncounter(encounterId: string): Promise<Encounter> {
  return requestJson<Encounter>(`/api/v1/encounters/${encounterId}/resume`, {
    method: 'POST',
  });
}

export function endEncounter(encounterId: string): Promise<Encounter> {
  return requestJson<Encounter>(`/api/v1/encounters/${encounterId}/end`, {
    method: 'POST',
  });
}
