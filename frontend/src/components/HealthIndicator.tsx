import { useEffect, useState } from 'react';
import { fetchHealth } from '../services/healthClient';
import type { HealthResponse } from '../types/health';

type HealthState =
  | { status: 'loading' }
  | { status: 'connected'; data: HealthResponse }
  | { status: 'disconnected'; error: string };

export function HealthIndicator() {
  const [state, setState] = useState<HealthState>({ status: 'loading' });
  const [refreshToken, setRefreshToken] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    setState({ status: 'loading' });

    fetchHealth(controller.signal)
      .then((data) => {
        setState({ status: 'connected', data });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) {
          return;
        }
        const message =
          error instanceof Error ? error.message : 'Unable to reach backend service.';
        setState({ status: 'disconnected', error: message });
      });

    return () => {
      controller.abort();
    };
  }, [refreshToken]);

  return (
    <section className="health-indicator" aria-live="polite" aria-label="Backend service health">
      <div className="health-indicator__row">
        <span className={`health-dot health-dot--${state.status}`} aria-hidden="true" />
        <div className="health-indicator__details">
          <strong>Backend API:</strong>{' '}
          {state.status === 'loading' && <span>Checking connection...</span>}
          {state.status === 'connected' && (
            <span>
              Connected ({state.data.service} v{state.data.version})
            </span>
          )}
          {state.status === 'disconnected' && (
            <span className="health-indicator__error">Disconnected ({state.error})</span>
          )}
        </div>
        <button
          type="button"
          className="health-indicator__retry"
          onClick={() => setRefreshToken((n) => n + 1)}
        >
          Recheck
        </button>
      </div>
    </section>
  );
}
