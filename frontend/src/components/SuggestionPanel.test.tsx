import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { SuggestionPanel } from './SuggestionPanel';
import type { SuggestionRecord } from '../types/suggestion';

describe('SuggestionPanel', () => {
  it('renders empty state and triggers generation when clicked', () => {
    const onGenerate = vi.fn();
    render(
      <SuggestionPanel
        suggestions={[]}
        isEncounterActive={true}
        isGenerating={false}
        onGenerateSuggestion={onGenerate}
      />
    );

    expect(screen.getByText(/No follow-up prompts yet/i)).toBeInTheDocument();
    fireEvent.click(
      screen.getByRole('button', { name: 'Generate Follow-up Prompt' })
    );
    expect(onGenerate).toHaveBeenCalledTimes(1);
  });

  it('renders suggestion text, evidence IDs, and clinician-judgment disclaimer', () => {
    const suggestions: SuggestionRecord[] = [
      {
        suggestion_id: 'sugg-1',
        kind: 'follow_up_question',
        text: 'Ask about recent exposure to new skin products.',
        evidence_ids: ['ev-audio-1', 'ev-image-1'],
        disclaimer: 'AI-generated suggestion — clinician judgment required.',
      },
    ];

    render(
      <SuggestionPanel
        suggestions={suggestions}
        isEncounterActive={true}
        isGenerating={false}
        onGenerateSuggestion={vi.fn()}
      />
    );

    expect(
      screen.getByText('Ask about recent exposure to new skin products.')
    ).toBeInTheDocument();
    expect(screen.getByText('ev-audio-1')).toBeInTheDocument();
    expect(screen.getByText('ev-image-1')).toBeInTheDocument();
    expect(
      screen.getByText('AI-generated suggestion — clinician judgment required.')
    ).toBeInTheDocument();
  });
});
