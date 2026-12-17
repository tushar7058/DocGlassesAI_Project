import { HealthIndicator } from './HealthIndicator';
import { ProviderStatusBar } from './ProviderStatusBar';
import { VisitControls } from './VisitControls';
import type { EncounterStatus } from '../types/encounter';

interface StatusBarProps {
  status: EncounterStatus | null;
  isSubmitting: boolean;
  onStartVisit: () => void;
  onPauseVisit: () => void;
  onResumeVisit: () => void;
  onEndVisit: () => void;
}

export function StatusBar({
  status,
  isSubmitting,
  onStartVisit,
  onPauseVisit,
  onResumeVisit,
  onEndVisit,
}: StatusBarProps) {
  return (
    <footer className="status-bar">
      <VisitControls
        status={status}
        isSubmitting={isSubmitting}
        onStartVisit={onStartVisit}
        onPauseVisit={onPauseVisit}
        onResumeVisit={onResumeVisit}
        onEndVisit={onEndVisit}
      />
      <div className="status-bar__right">
        <ProviderStatusBar />
        <div className="status-bar__health">
          <HealthIndicator />
        </div>
      </div>
    </footer>
  );
}
