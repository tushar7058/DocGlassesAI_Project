export interface TranscriptSegment {
  segment_id: string;
  sequence: number;
  text: string;
  is_final: boolean;
  start_ms: number;
  end_ms: number;
  evidence_id?: string;
}

export type StreamServerEvent =
  | {
      type: 'transcript.partial';
      segment_id: string;
      sequence: number;
      text: string;
      is_final: false;
      start_ms: number;
      end_ms: number;
    }
  | {
      type: 'transcript.final';
      segment_id: string;
      sequence: number;
      text: string;
      is_final: true;
      start_ms: number;
      end_ms: number;
      evidence_id: string;
    }
  | {
      type: 'suggestion.created';
      suggestion_id: string;
      text: string;
      kind: 'follow_up_question';
      evidence_ids: string[];
      disclaimer: string;
    }
  | {
      type: 'error';
      code: string;
      message: string;
      retryable: boolean;
    }
  | {
      type: 'pong';
    };

export type StreamConnectionState =
  | 'disconnected'
  | 'connecting'
  | 'connected'
  | 'reconnecting'
  | 'error';
