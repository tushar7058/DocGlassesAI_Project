import { HealthIndicator } from './HealthIndicator';
import { ProviderStatusBar } from './ProviderStatusBar';
import { VisitControls } from './VisitControls';
import type { EncounterStatus } from '../types/encounter';

interface StatusBarProps {
  status: EncounterStatus | null;
  isSubmitting: boolean;
  canReset: boolean;
  onStartVisit: () => void;
  onPauseVisit: () => void;
  onResumeVisit: () => void;
  onEndVisit: () => void;
  onResetDemo: () => void;
}

export function StatusBar({
  status,
  isSubmitting,
  canReset,
  onStartVisit,
  onPauseVisit,
  onResumeVisit,
  onEndVisit,
  onResetDemo,
}: StatusBarProps) {
  return (
    <footer className="status-bar">
      <VisitControls
        status={status}
        isSubmitting={isSubmitting}
        canReset={canReset}
        onStartVisit={onStartVisit}
        onPauseVisit={onPauseVisit}
        onResumeVisit={onResumeVisit}
        onEndVisit={onEndVisit}
        onResetDemo={onResetDemo}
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
