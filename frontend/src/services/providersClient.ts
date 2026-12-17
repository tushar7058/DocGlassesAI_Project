import { getApiBaseUrl } from './healthClient';
import type {
  ProviderMode,
  ProvidersStatusResponse,
} from '../types/providers';

export async function fetchProviders(
  signal?: AbortSignal
): Promise<ProvidersStatusResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/v1/providers`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    signal,
  });
  if (!response.ok) {
    throw new Error(`Failed to fetch providers (${response.status})`);
  }
  return (await response.json()) as ProvidersStatusResponse;
}

export async function switchProviderProfile(
  profile: ProviderMode
): Promise<ProvidersStatusResponse> {
  const response = await fetch(`${getApiBaseUrl()}/api/v1/providers`, {
    method: 'PATCH',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ profile }),
  });
  if (!response.ok) {
    throw new Error(`Failed to switch provider profile (${response.status})`);
  }
  return (await response.json()) as ProvidersStatusResponse;
}
