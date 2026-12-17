import { getAuthHeaders } from './authClient';
import { EncounterApiError } from './encounterClient';
import { getApiBaseUrl } from './healthClient';
import type { ApiErrorEnvelope } from '../types/encounter';
import type { SuggestionRecord } from '../types/suggestion';

export async function generateSuggestion(
  encounterId: string
): Promise<SuggestionRecord | null> {
  const response = await fetch(
    `${getApiBaseUrl()}/api/v1/encounters/${encounterId}/suggestions`,
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        ...getAuthHeaders(),
      },
    }
  );

  if (!response.ok) {
    let code = 'HTTP_ERROR';
    let message = `Suggestion generation failed (${response.status})`;
    try {
      const payload = (await response.json()) as Partial<ApiErrorEnvelope>;
      if (payload.error?.message) message = payload.error.message;
      if (payload.error?.code) code = payload.error.code;
    } catch {
      // Ignore non-JSON error bodies.
    }
    throw new EncounterApiError(message, code, response.status);
  }

  return (await response.json()) as SuggestionRecord | null;
}

export async function fetchSuggestions(
  encounterId: string
): Promise<SuggestionRecord[]> {
  const response = await fetch(
    `${getApiBaseUrl()}/api/v1/encounters/${encounterId}/suggestions`,
    {
      method: 'GET',
      headers: {
        Accept: 'application/json',
        ...getAuthHeaders(),
      },
    }
  );

  if (!response.ok) {
    throw new EncounterApiError(
      `Failed to load suggestions (${response.status})`,
      'HTTP_ERROR',
      response.status
    );
  }

  return (await response.json()) as SuggestionRecord[];
}
