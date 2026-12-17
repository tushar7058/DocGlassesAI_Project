import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProviderStatusBar } from './ProviderStatusBar';
import * as providersClient from '../services/providersClient';

describe('ProviderStatusBar', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('loads provider readiness and switches to cloud profile with notice', async () => {
    vi.spyOn(providersClient, 'fetchProviders').mockResolvedValue({
      profile: 'mock',
      sequential_inference: true,
      stt: { name: 'mock', mode: 'mock', status: 'ready' },
      vision: { name: 'mock-vision', mode: 'mock', status: 'ready' },
      ocr: { name: 'mock-ocr', mode: 'mock', status: 'ready' },
      llm: { name: 'mock', mode: 'mock', status: 'ready' },
    });

    vi.spyOn(providersClient, 'switchProviderProfile').mockResolvedValue({
      profile: 'cloud',
      sequential_inference: true,
      stt: { name: 'deepgram', mode: 'cloud', status: 'ready' },
      vision: { name: 'gemini-vision', mode: 'cloud', status: 'ready' },
      ocr: { name: 'gemini-ocr', mode: 'cloud', status: 'ready' },
      llm: { name: 'gemini', mode: 'cloud', status: 'ready' },
    });

    render(<ProviderStatusBar />);

    const select = await screen.findByLabelText('Model Profile');
    expect(select).toHaveValue('mock');

    fireEvent.change(select, { target: { value: 'cloud' } });

    await waitFor(() => {
      expect(
        screen.getByText(/Cloud AI active — synthetic data only/i)
      ).toBeInTheDocument();
    });
    expect(screen.getByText(/deepgram \(ready\)/i)).toBeInTheDocument();
  });
});
