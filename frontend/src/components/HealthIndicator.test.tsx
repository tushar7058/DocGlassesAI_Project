import { render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { HealthIndicator } from './HealthIndicator';
import * as healthClient from '../services/healthClient';

describe('HealthIndicator', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('shows connected state when health check succeeds', async () => {
    vi.spyOn(healthClient, 'fetchHealth').mockResolvedValue({
      status: 'ok',
      service: 'doclens-api',
      version: '0.1.0',
    });

    render(<HealthIndicator />);

    expect(screen.getByText(/Checking connection/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText(/Connected \(doclens-api v0.1.0\)/i)).toBeInTheDocument();
    });
  });

  it('shows disconnected state when health check fails', async () => {
    vi.spyOn(healthClient, 'fetchHealth').mockRejectedValue(
      new Error('Network error')
    );

    render(<HealthIndicator />);

    await waitFor(() => {
      expect(screen.getByText(/Disconnected \(Network error\)/i)).toBeInTheDocument();
    });
  });
});
