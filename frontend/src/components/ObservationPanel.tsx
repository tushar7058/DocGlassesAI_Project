import type { EvidenceRecord } from '../types/evidence';

interface ObservationPanelProps {
  observations: EvidenceRecord[];
}

export function ObservationPanel({ observations }: ObservationPanelProps) {
  if (observations.length === 0) {
    return (
      <div className="panel__placeholder">
        <p>
          No visual observations yet. Capture a frame or upload a synthetic image
          during an active visit.
        </p>
      </div>
    );
  }

  return (
    <div className="observation-list" aria-label="Visual observations">
      {observations.map((item) => (
        <article key={item.evidence_id} className="observation-card">
          <div className="observation-card__header">
            <span className="observation-card__source">
              Source: {item.content.source} ({item.content.mime_type})
            </span>
            <time dateTime={item.captured_at} className="observation-card__time">
              {new Date(item.captured_at).toLocaleTimeString()}
            </time>
          </div>
          <p className="observation-card__description">
            {item.content.description}
          </p>
          <p className="observation-card__meta">
            Asset ID: <code>{item.source_asset_id ?? 'none'}</code> · Provider:{' '}
            {item.provider}
          </p>
          <p className="observation-card__disclaimer">
            {item.content.limitations || 'Image description only; not a diagnosis.'}
          </p>
        </article>
      ))}
    </div>
  );
}
