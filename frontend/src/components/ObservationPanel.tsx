import type {
  DocumentEvidenceContent,
  EvidenceRecord,
  ImageEvidenceContent,
} from '../types/evidence';

interface ObservationPanelProps {
  observations: EvidenceRecord[];
}

function isDocumentContent(
  record: EvidenceRecord
): record is EvidenceRecord & { content: DocumentEvidenceContent } {
  return record.source_type === 'document_ocr';
}

export function ObservationPanel({ observations }: ObservationPanelProps) {
  if (observations.length === 0) {
    return (
      <div className="panel__placeholder">
        <p>
          No visual or document observations yet. Capture a frame or upload a
          synthetic image/report during an active visit.
        </p>
      </div>
    );
  }

  return (
    <div className="observation-list" aria-label="Visual and document observations">
      {observations.map((item) => {
        if (isDocumentContent(item)) {
          return (
            <article key={item.evidence_id} className="observation-card">
              <div className="observation-card__header">
                <span className="observation-card__source">
                  Document ({item.content.mime_type}, {item.content.pages} page
                  {item.content.pages === 1 ? '' : 's'})
                </span>
                <time dateTime={item.captured_at} className="observation-card__time">
                  {new Date(item.captured_at).toLocaleTimeString()}
                </time>
              </div>
              <pre className="observation-card__document-text">
                {item.content.text}
              </pre>
              <p className="observation-card__meta">
                Asset ID: <code>{item.source_asset_id ?? 'none'}</code> · Provider:{' '}
                {item.provider} · Status: {item.review_status}
              </p>
              <p className="observation-card__disclaimer">
                {item.content.notice ||
                  'OCR text may contain errors; verify against source document.'}
              </p>
            </article>
          );
        }

        const imageContent = item.content as ImageEvidenceContent;
        return (
          <article key={item.evidence_id} className="observation-card">
            <div className="observation-card__header">
              <span className="observation-card__source">
                Source: {imageContent.source} ({imageContent.mime_type})
              </span>
              <time dateTime={item.captured_at} className="observation-card__time">
                {new Date(item.captured_at).toLocaleTimeString()}
              </time>
            </div>
            <p className="observation-card__description">
              {imageContent.description}
            </p>
            <p className="observation-card__meta">
              Asset ID: <code>{item.source_asset_id ?? 'none'}</code> · Provider:{' '}
              {item.provider}
            </p>
            <p className="observation-card__disclaimer">
              {imageContent.limitations ||
                'Image description only; not a diagnosis.'}
            </p>
          </article>
        );
      })}
    </div>
  );
}
