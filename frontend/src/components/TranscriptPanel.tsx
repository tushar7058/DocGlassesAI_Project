import type { TranscriptSegment } from '../types/transcript';

interface TranscriptPanelProps {
  segments: TranscriptSegment[];
  micPermissionError: string | null;
  streamState: string;
}

function formatMs(ms: number): string {
  const totalSeconds = Math.floor(ms / 1000);
  const mins = Math.floor(totalSeconds / 60);
  const secs = totalSeconds % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export function TranscriptPanel({
  segments,
  micPermissionError,
  streamState,
}: TranscriptPanelProps) {
  return (
    <div className="transcript-panel" aria-label="Live transcript">
      <div className="transcript-panel__status">
        Audio stream: <strong>{streamState}</strong>
      </div>

      {micPermissionError && (
        <div className="camera-notice" role="status">
          {micPermissionError}
        </div>
      )}

      {segments.length === 0 ? (
        <div className="panel__placeholder">
          <p>
            No transcript segments yet. Start a visit and grant microphone
            access to capture synthetic consultation speech.
          </p>
        </div>
      ) : (
        <ul className="transcript-list">
          {segments.map((seg) => (
            <li
              key={seg.segment_id}
              className={`transcript-item ${seg.is_final ? 'transcript-item--final' : 'transcript-item--partial'}`}
            >
              <span className="transcript-item__time">
                [{formatMs(seg.start_ms)}–{formatMs(seg.end_ms)}]
              </span>{' '}
              <span className="transcript-item__badge">
                {seg.is_final ? 'Final' : 'Interim'}
              </span>{' '}
              <span className="transcript-item__text">{seg.text}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
