import type { EncounterStatus } from '../types/encounter';

interface VisitControlsProps {
  status: EncounterStatus | null;
  isSubmitting: boolean;
  onStartVisit: () => void;
  onPauseVisit: () => void;
  onResumeVisit: () => void;
  onEndVisit: () => void;
}

export function VisitControls({
  status,
  isSubmitting,
  onStartVisit,
  onPauseVisit,
  onResumeVisit,
  onEndVisit,
}: VisitControlsProps) {
  const canStart =
    status === null || status === 'completed' || status === 'failed';
  const canPause = status === 'active';
  const canResume = status === 'paused';
  const canEnd = status === 'active' || status === 'paused';

  return (
    <div className="visit-controls" role="group" aria-label="Visit lifecycle controls">
      <button
        type="button"
        className="btn btn--primary"
        disabled={isSubmitting || !canStart}
        onClick={onStartVisit}
      >
        Start Visit
      </button>
      <button
        type="button"
        className="btn"
        disabled={isSubmitting || !canPause}
        onClick={onPauseVisit}
      >
        Pause
      </button>
      <button
        type="button"
        className="btn"
        disabled={isSubmitting || !canResume}
        onClick={onResumeVisit}
      >
        Resume
      </button>
      <button
        type="button"
        className="btn btn--danger"
        disabled={isSubmitting || !canEnd}
        onClick={onEndVisit}
      >
        End Visit
      </button>
    </div>
  );
}
