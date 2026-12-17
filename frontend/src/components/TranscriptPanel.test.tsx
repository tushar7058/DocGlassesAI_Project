import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { TranscriptPanel } from './TranscriptPanel';
import type { TranscriptSegment } from '../types/transcript';

describe('TranscriptPanel', () => {
  it('renders empty state and microphone notice when provided', () => {
    render(
      <TranscriptPanel
        segments={[]}
        micPermissionError="Microphone permission was denied."
        streamState="disconnected"
      />
    );

    expect(screen.getByRole('status')).toHaveTextContent(
      /Microphone permission was denied/i
    );
    expect(screen.getByText(/No transcript segments yet/i)).toBeInTheDocument();
  });

  it('renders timestamped final and interim segments', () => {
    const segments: TranscriptSegment[] = [
      {
        segment_id: 'seg-1',
        sequence: 0,
        text: 'My forearm has been itchy for three days.',
        is_final: true,
        start_ms: 0,
        end_ms: 2000,
        evidence_id: 'ev-1',
      },
    ];

    render(
      <TranscriptPanel
        segments={segments}
        micPermissionError={null}
        streamState="connected"
      />
    );

    expect(screen.getByText('[00:00–00:02]')).toBeInTheDocument();
    expect(screen.getByText('Final')).toBeInTheDocument();
    expect(
      screen.getByText('My forearm has been itchy for three days.')
    ).toBeInTheDocument();
  });
});
