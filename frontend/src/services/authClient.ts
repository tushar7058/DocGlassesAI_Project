import { getApiBaseUrl } from './healthClient';
import type {
  AuthConfigResponse,
  AuthSessionResponse,
  DoctorProfile,
} from '../types/auth';

const TOKEN_STORAGE_KEY = 'doclens_auth_token';
const DOCTOR_STORAGE_KEY = 'doclens_auth_doctor';

export function getStoredToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function getStoredDoctor(): DoctorProfile | null {
  try {
    const raw = window.localStorage.getItem(DOCTOR_STORAGE_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as DoctorProfile;
  } catch {
    return null;
  }
}

export function saveAuthSession(session: AuthSessionResponse): void {
  try {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, session.access_token);
    window.localStorage.setItem(
      DOCTOR_STORAGE_KEY,
      JSON.stringify(session.doctor)
    );
  } catch {
    // Ignore storage errors in restricted contexts.
  }
}

export function clearAuthSession(): void {
  try {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    window.localStorage.removeItem(DOCTOR_STORAGE_KEY);
  } catch {
    // Ignore storage errors.
  }
}

export function getAuthHeaders(): Record<string, string> {
  const token = getStoredToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function fetchAuthConfig(): Promise<AuthConfigResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/v1/auth/config`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
  });
  if (!response.ok) {
    return {
      auth_required: false,
      google_client_id: import.meta.env.VITE_GOOGLE_CLIENT_ID || null,
    };
  }
  const data = (await response.json()) as AuthConfigResponse;
  return {
    auth_required: data.auth_required,
    google_client_id:
      data.google_client_id || import.meta.env.VITE_GOOGLE_CLIENT_ID || null,
  };
}

export async function signInWithGoogleIdToken(
  idToken: string
): Promise<AuthSessionResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/v1/auth/google`, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ id_token: idToken }),
  });

  if (!response.ok) {
    let message = `Google sign-in failed (${response.status})`;
    try {
      const err = (await response.json()) as {
        error?: { message?: string };
      };
      if (err.error?.message) message = err.error.message;
    } catch {
      // Keep fallback message.
    }
    throw new Error(message);
  }

  const session = (await response.json()) as AuthSessionResponse;
  saveAuthSession(session);
  return session;
}

export async function signOutDoctor(): Promise<void> {
  clearAuthSession();
  try {
    await fetch(`${getApiBaseUrl()}/api/v1/auth/logout`, {
      method: 'POST',
    });
  } catch {
    // Best-effort stateless logout.
  }
}
