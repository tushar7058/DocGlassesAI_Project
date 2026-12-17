import type { SuggestionRecord } from '../types/suggestion';

interface SuggestionPanelProps {
  suggestions: SuggestionRecord[];
  isEncounterActive: boolean;
  isGenerating: boolean;
  onGenerateSuggestion: () => void;
}

export function SuggestionPanel({
  suggestions,
  isEncounterActive,
  isGenerating,
  onGenerateSuggestion,
}: SuggestionPanelProps) {
  return (
    <div className="suggestion-panel" aria-label="Follow-up suggestions">
      <div className="suggestion-panel__toolbar">
        <button
          type="button"
          className="btn btn--primary"
          disabled={!isEncounterActive || isGenerating}
          onClick={onGenerateSuggestion}
        >
          {isGenerating ? 'Generating...' : 'Generate Follow-up Prompt'}
        </button>
      </div>

      {suggestions.length === 0 ? (
        <div className="panel__placeholder">
          <p>
            No follow-up prompts yet. Capture speech or an image during an active
            visit to generate evidence-grounded questions.
          </p>
        </div>
      ) : (
        <div className="suggestion-list">
          {suggestions.map((item) => (
            <article key={item.suggestion_id} className="suggestion-card">
              <p className="suggestion-card__text">{item.text}</p>
              <p className="suggestion-card__evidence">
                Evidence IDs:{' '}
                {item.evidence_ids.map((id) => (
                  <code key={id} className="evidence-chip">
                    {id}
                  </code>
                ))}
              </p>
              <p className="suggestion-card__disclaimer">
                {item.disclaimer ||
                  'AI-generated suggestion — clinician judgment required.'}
              </p>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
