import { useEffect, useState } from 'react';
import {
  fetchProviders,
  switchProviderProfile,
} from '../services/providersClient';
import type {
  ProviderMode,
  ProvidersStatusResponse,
} from '../types/providers';

export function ProviderStatusBar() {
  const [providers, setProviders] = useState<ProvidersStatusResponse | null>(
    null
  );
  const [error, setError] = useState<string | null>(null);
  const [isSwitching, setIsSwitching] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    fetchProviders(controller.signal)
      .then((data) => {
        setProviders(data);
        setError(null);
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setError(
          err instanceof Error ? err.message : 'Unable to load providers.'
        );
      });
    return () => {
      controller.abort();
    };
  }, []);

  async function handleProfileChange(profile: ProviderMode) {
    setIsSwitching(true);
    setError(null);
    try {
      const updated = await switchProviderProfile(profile);
      setProviders(updated);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Failed to switch provider profile.'
      );
    } finally {
      setIsSwitching(false);
    }
  }

  if (error) {
    return (
      <div className="provider-bar provider-bar--error" role="status">
        Providers: {error}
      </div>
    );
  }

  if (!providers) {
    return <div className="provider-bar">Providers: loading...</div>;
  }

  const hasCloud =
    providers.stt.mode === 'cloud' ||
    providers.vision.mode === 'cloud' ||
    providers.ocr.mode === 'cloud' ||
    providers.llm.mode === 'cloud';

  return (
    <div className="provider-bar" aria-label="AI provider configuration">
      <label className="provider-bar__select">
        <span>Model Profile:</span>
        <select
          aria-label="Model Profile"
          disabled={isSwitching}
          value={providers.profile === 'mixed' ? 'mock' : providers.profile}
          onChange={(e) => {
            void handleProfileChange(e.target.value as ProviderMode);
          }}
        >
          <option value="mock">Mock</option>
          <option value="local">Local (Ollama / Whisper / Tesseract)</option>
          <option value="cloud">Cloud (Gemini / Deepgram)</option>
        </select>
      </label>

      <span className="provider-bar__summary">
        STT: {providers.stt.name} ({providers.stt.status}) · Vision:{' '}
        {providers.vision.name} ({providers.vision.status}) · LLM:{' '}
        {providers.llm.name} ({providers.llm.status})
      </span>

      {hasCloud && (
        <span className="provider-bar__cloud-notice" role="note">
          Cloud AI active — synthetic data only
        </span>
      )}
    </div>
  );
}
