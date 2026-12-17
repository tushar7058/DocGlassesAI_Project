import { getAuthHeaders } from './authClient';
import { EncounterApiError } from './encounterClient';
import { getApiBaseUrl } from './healthClient';
import type { ApiErrorEnvelope } from '../types/encounter';
import type { NotePatchPayload, NoteRecord } from '../types/note';

export async function fetchNote(encounterId: string): Promise<NoteRecord> {
  const response = await fetch(
    `${getApiBaseUrl()}/api/v1/encounters/${encounterId}/note`,
    {
      method: 'GET',
      headers: { Accept: 'application/json', ...getAuthHeaders() },
    }
  );

  if (!response.ok) {
    throw new EncounterApiError(
      `Failed to load clinical note (${response.status})`,
      'HTTP_ERROR',
      response.status
    );
  }

  return (await response.json()) as NoteRecord;
}

export async function updateNote(
  encounterId: string,
  payload: NotePatchPayload
): Promise<NoteRecord> {
  const response = await fetch(
    `${getApiBaseUrl()}/api/v1/encounters/${encounterId}/note`,
    {
      method: 'PATCH',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        ...getAuthHeaders(),
      },
      body: JSON.stringify(payload),
    }
  );

  if (!response.ok) {
    let code = 'HTTP_ERROR';
    let message = `Failed to save note (${response.status})`;
    try {
      const err = (await response.json()) as Partial<ApiErrorEnvelope>;
      if (err.error?.message) message = err.error.message;
      if (err.error?.code) code = err.error.code;
    } catch {
      // Ignore non-JSON error bodies.
    }
    throw new EncounterApiError(message, code, response.status);
  }

  return (await response.json()) as NoteRecord;
}

export async function exportNoteMarkdown(encounterId: string): Promise<string> {
  const response = await fetch(
    `${getApiBaseUrl()}/api/v1/encounters/${encounterId}/export?format=md`,
    { method: 'GET', headers: getAuthHeaders() }
  );

  if (!response.ok) {
    throw new EncounterApiError(
      `Failed to export note (${response.status})`,
      'HTTP_ERROR',
      response.status
    );
  }

  return response.text();
}

export async function downloadReportPdf(encounterId: string): Promise<Blob> {
  const response = await fetch(
    `${getApiBaseUrl()}/api/v1/encounters/${encounterId}/report.pdf`,
    { method: 'GET', headers: getAuthHeaders() }
  );

  if (!response.ok) {
    throw new EncounterApiError(
      `Failed to download PDF report (${response.status})`,
      'HTTP_ERROR',
      response.status
    );
  }

  return response.blob();
}
