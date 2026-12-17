import { getAuthHeaders } from './authClient';
import { EncounterApiError } from './encounterClient';
import { getApiBaseUrl } from './healthClient';
import type { ApiErrorEnvelope } from '../types/encounter';
import type { EvidenceRecord, ImageCaptureSource } from '../types/evidence';

export const MAX_IMAGE_BYTES = 5 * 1024 * 1024;
export const MAX_DOCUMENT_BYTES = 10 * 1024 * 1024;
export const ALLOWED_CLIENT_IMAGE_TYPES = new Set([
  'image/jpeg',
  'image/jpg',
  'image/png',
  'image/webp',
]);
export const ALLOWED_CLIENT_DOCUMENT_TYPES = new Set([
  'application/pdf',
  'image/jpeg',
  'image/jpg',
  'image/png',
]);

export function validateClientImageFile(file: Blob): string | null {
  if (file.size === 0) {
    return 'Selected image file is empty.';
  }
  if (file.size > MAX_IMAGE_BYTES) {
    return 'Image exceeds the 5 MB upload limit.';
  }
  const mime = file.type.split(';')[0].trim().toLowerCase();
  if (mime && !ALLOWED_CLIENT_IMAGE_TYPES.has(mime)) {
    return `Unsupported image format (${mime}). Use JPEG, PNG, or WebP.`;
  }
  return null;
}

export function validateClientDocumentFile(file: Blob): string | null {
  if (file.size === 0) {
    return 'Selected document file is empty.';
  }
  if (file.size > MAX_DOCUMENT_BYTES) {
    return 'Document exceeds the 10 MB upload limit.';
  }
  const mime = file.type.split(';')[0].trim().toLowerCase();
  if (mime && !ALLOWED_CLIENT_DOCUMENT_TYPES.has(mime)) {
    return `Unsupported document format (${mime}). Use PDF, JPEG, or PNG.`;
  }
  return null;
}

interface FastApiDetailPayload {
  detail?: string | Array<{ msg?: string }>;
}

function extractErrorMessage(
  raw: Partial<ApiErrorEnvelope> & FastApiDetailPayload,
  fallback: string
): { code: string; message: string } {
  if (raw.error?.message) {
    return {
      code: raw.error.code ?? 'HTTP_ERROR',
      message: raw.error.message,
    };
  }
  if (typeof raw.detail === 'string') {
    return { code: 'VALIDATION_ERROR', message: raw.detail };
  }
  if (Array.isArray(raw.detail) && raw.detail.length > 0) {
    const messages = raw.detail
      .map((item) => item.msg)
      .filter((msg): msg is string => Boolean(msg));
    if (messages.length > 0) {
      return { code: 'VALIDATION_ERROR', message: messages.join('; ') };
    }
  }
  return { code: 'HTTP_ERROR', message: fallback };
}

export async function uploadEncounterImage(
  encounterId: string,
  file: Blob,
  source: ImageCaptureSource,
  filename = 'capture.jpg',
  signal?: AbortSignal
): Promise<EvidenceRecord> {
  const formData = new FormData();
  formData.append('file', file, filename);
  formData.append('source', source);
  formData.append('captured_at', new Date().toISOString());

  const response = await fetch(
    `${getApiBaseUrl()}/api/v1/encounters/${encounterId}/images`,
    {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
      signal,
    }
  );

  if (!response.ok) {
    let code = 'HTTP_ERROR';
    let message = `Image upload failed with status ${response.status}`;

    try {
      const payload = (await response.json()) as Partial<ApiErrorEnvelope> &
        FastApiDetailPayload;
      const parsed = extractErrorMessage(payload, message);
      code = parsed.code;
      message = parsed.message;
    } catch {
      // Fall back to HTTP status message if response is not JSON.
    }

    throw new EncounterApiError(message, code, response.status);
  }

  return (await response.json()) as EvidenceRecord;
}

export async function uploadEncounterDocument(
  encounterId: string,
  file: Blob,
  filename = 'report.pdf',
  signal?: AbortSignal
): Promise<EvidenceRecord> {
  const formData = new FormData();
  formData.append('file', file, filename);
  formData.append('captured_at', new Date().toISOString());

  const response = await fetch(
    `${getApiBaseUrl()}/api/v1/encounters/${encounterId}/documents`,
    {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
      signal,
    }
  );

  if (!response.ok) {
    let code = 'HTTP_ERROR';
    let message = `Document upload failed with status ${response.status}`;

    try {
      const payload = (await response.json()) as Partial<ApiErrorEnvelope> &
        FastApiDetailPayload;
      const parsed = extractErrorMessage(payload, message);
      code = parsed.code;
      message = parsed.message;
    } catch {
      // Fall back to HTTP status message if response is not JSON.
    }

    throw new EncounterApiError(message, code, response.status);
  }

  return (await response.json()) as EvidenceRecord;
}

export async function fetchEncounterEvidence(
  encounterId: string
): Promise<EvidenceRecord[]> {
  const response = await fetch(
    `${getApiBaseUrl()}/api/v1/encounters/${encounterId}/evidence`,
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
      `Failed to load evidence (${response.status})`,
      'HTTP_ERROR',
      response.status
    );
  }

  return (await response.json()) as EvidenceRecord[];
}
