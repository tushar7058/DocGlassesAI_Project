import { HealthIndicator } from './HealthIndicator';
import { ProviderStatusBar } from './ProviderStatusBar';
import { VisitControls } from './VisitControls';
import type { EncounterStatus } from '../types/encounter';

interface StatusBarProps {
  status: EncounterStatus | null;
  isSubmitting: boolean;
  canReset: boolean;
  patientId: string;
  onPatientIdChange: (value: string) => void;
  startDisabledReason?: string | null;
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
  patientId,
  onPatientIdChange,
  startDisabledReason,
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
        patientId={patientId}
        onPatientIdChange={onPatientIdChange}
        startDisabledReason={startDisabledReason}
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
