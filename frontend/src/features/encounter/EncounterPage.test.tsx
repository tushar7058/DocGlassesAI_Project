import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { EncounterPage } from './EncounterPage';
import * as authClient from '../../services/authClient';
import * as encounterClient from '../../services/encounterClient';
import * as healthClient from '../../services/healthClient';
import type { Encounter } from '../../types/encounter';

function makeEncounter(status: Encounter['status']): Encounter {
  return {
    encounter_id: '11111111-1111-1111-1111-111111111111',
    status,
    mode: 'synthetic_demo',
    locale: 'en-IN',
    created_at: '2026-01-01T10:00:00Z',
    ended_at: status === 'completed' ? '2026-01-01T10:05:00Z' : null,
  };
}

describe('EncounterPage', () => {
  beforeEach(() => {
    vi.spyOn(healthClient, 'fetchHealth').mockResolvedValue({
      status: 'ok',
      service: 'doclens-api',
      version: '0.1.0',
    });
    vi.spyOn(authClient, 'fetchAuthConfig').mockResolvedValue({
      auth_required: false,
      google_client_id: null,
    });
    vi.spyOn(authClient, 'getStoredDoctor').mockReturnValue(null);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders safety notice, two-column layout, and initial Start Visit control', () => {
    render(<EncounterPage />);

    expect(
      screen.getByText(/Demo only — use synthetic data\. Not for diagnosis or treatment\./i)
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/Visual capture panel/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Consultation context panel/i)).toBeInTheDocument();

    expect(screen.getByRole('button', { name: 'Start Visit' })).toBeEnabled();
    expect(screen.getByRole('button', { name: 'Pause' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Resume' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'End Visit' })).toBeDisabled();
  });

  it('walks through start, pause, resume, and end visit lifecycle', async () => {
    vi.spyOn(encounterClient, 'createEncounter').mockResolvedValue(
      makeEncounter('created')
    );
    vi.spyOn(encounterClient, 'startEncounter').mockResolvedValue(
      makeEncounter('active')
    );
    vi.spyOn(encounterClient, 'pauseEncounter').mockResolvedValue(
      makeEncounter('paused')
    );
    vi.spyOn(encounterClient, 'resumeEncounter').mockResolvedValue(
      makeEncounter('active')
    );
    vi.spyOn(encounterClient, 'endEncounter').mockResolvedValue(
      makeEncounter('completed')
    );

    render(<EncounterPage />);

    fireEvent.click(screen.getByRole('button', { name: 'Start Visit' }));
    await waitFor(() => {
      expect(screen.getByText('active')).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: 'Pause' })).toBeEnabled();
    expect(screen.getByRole('button', { name: 'End Visit' })).toBeEnabled();

    fireEvent.click(screen.getByRole('button', { name: 'Pause' }));
    await waitFor(() => {
      expect(screen.getByText('paused')).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: 'Resume' })).toBeEnabled();

    fireEvent.click(screen.getByRole('button', { name: 'Resume' }));
    await waitFor(() => {
      expect(screen.getByText('active')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'End Visit' }));
    await waitFor(() => {
      expect(screen.getByText('completed')).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: 'Start Visit' })).toBeEnabled();
  });

  it('displays error banner when an API request fails and allows dismissal', async () => {
    vi.spyOn(encounterClient, 'createEncounter').mockRejectedValue(
      new Error('Backend unavailable')
    );

    render(<EncounterPage />);

    fireEvent.click(screen.getByRole('button', { name: 'Start Visit' }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Backend unavailable');
    });

    fireEvent.click(screen.getByRole('button', { name: 'Dismiss' }));
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Start Visit' })).toBeEnabled();
  });

  it('resets active encounter state and restores idle pre-visit UI via Reset Demo', async () => {
    vi.spyOn(encounterClient, 'createEncounter').mockResolvedValue(
      makeEncounter('created')
    );
    vi.spyOn(encounterClient, 'startEncounter').mockResolvedValue(
      makeEncounter('active')
    );

    render(<EncounterPage />);

    const resetButton = screen.getByRole('button', { name: 'Reset Demo' });
    expect(resetButton).toBeDisabled();

    fireEvent.click(screen.getByRole('button', { name: 'Start Visit' }));
    await waitFor(() => {
      expect(screen.getByText('active')).toBeInTheDocument();
    });

    expect(resetButton).toBeEnabled();
    fireEvent.click(resetButton);

    expect(screen.getByText('idle')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Start Visit' })).toBeEnabled();
    expect(screen.getByRole('button', { name: 'Pause' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'End Visit' })).toBeDisabled();
    expect(resetButton).toBeDisabled();
  });

  it('passes custom Patient ID on start and displays doctor badge and email delivery status', async () => {
    vi.spyOn(authClient, 'getStoredDoctor').mockReturnValue({
      email: 'dr.ada@example.com',
      name: 'Ada Lovelace',
    });
    const createSpy = vi
      .spyOn(encounterClient, 'createEncounter')
      .mockResolvedValue({
        ...makeEncounter('created'),
        patient_id: 'DEMO-PAT-555',
        doctor_email: 'dr.ada@example.com',
      });
    vi.spyOn(encounterClient, 'startEncounter').mockResolvedValue({
      ...makeEncounter('active'),
      patient_id: 'DEMO-PAT-555',
      doctor_email: 'dr.ada@example.com',
    });
    vi.spyOn(encounterClient, 'endEncounter').mockResolvedValue({
      ...makeEncounter('completed'),
      patient_id: 'DEMO-PAT-555',
      doctor_email: 'dr.ada@example.com',
      email_delivery_status: 'queued',
    });

    render(<EncounterPage />);

    expect(
      screen.getByText(/Dr\. Ada Lovelace \(dr\.ada@example\.com\)/i)
    ).toBeInTheDocument();

    const patientInput = screen.getByLabelText('Synthetic Patient ID');
    fireEvent.change(patientInput, { target: { value: 'DEMO-PAT-555' } });
    fireEvent.click(screen.getByRole('button', { name: 'Start Visit' }));

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith({
        mode: 'synthetic_demo',
        locale: 'en-IN',
        patient_id: 'DEMO-PAT-555',
      });
    });

    fireEvent.click(screen.getByRole('button', { name: 'End Visit' }));
    await waitFor(() => {
      expect(
        screen.getByText(/Report Email: queued \(dr\.ada@example\.com\)/i)
      ).toBeInTheDocument();
    });
  });
});
