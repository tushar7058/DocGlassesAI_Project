import { getStoredToken } from './authClient';
import { getApiBaseUrl } from './healthClient';
import type {
  StreamConnectionState,
  StreamServerEvent,
} from '../types/transcript';

export interface StreamClientOptions {
  encounterId: string;
  maxReconnectAttempts?: number;
  reconnectDelayMs?: number;
  onEvent: (event: StreamServerEvent) => void;
  onStateChange: (state: StreamConnectionState) => void;
  webSocketFactory?: (url: string) => WebSocket;
}

export function buildStreamWsUrl(encounterId: string): string {
  const base = getApiBaseUrl().replace(/^http/, 'ws');
  const token = getStoredToken();
  const query = token ? `?token=${encodeURIComponent(token)}` : '';
  return `${base}/api/v1/encounters/${encounterId}/stream${query}`;
}

export class EncounterStreamClient {
  private readonly encounterId: string;
  private readonly maxReconnectAttempts: number;
  private readonly reconnectDelayMs: number;
  private readonly onEvent: (event: StreamServerEvent) => void;
  private readonly onStateChange: (state: StreamConnectionState) => void;
  private readonly webSocketFactory: (url: string) => WebSocket;

  private ws: WebSocket | null = null;
  private intentionallyClosed = false;
  private reconnectAttempts = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(options: StreamClientOptions) {
    this.encounterId = options.encounterId;
    this.maxReconnectAttempts = options.maxReconnectAttempts ?? 3;
    this.reconnectDelayMs = options.reconnectDelayMs ?? 1000;
    this.onEvent = options.onEvent;
    this.onStateChange = options.onStateChange;
    this.webSocketFactory =
      options.webSocketFactory ?? ((url: string) => new WebSocket(url));
  }

  connect(): void {
    this.intentionallyClosed = false;
    this.openSocket();
  }

  private openSocket(): void {
    this.onStateChange(
      this.reconnectAttempts > 0 ? 'reconnecting' : 'connecting'
    );
    const socket = this.webSocketFactory(buildStreamWsUrl(this.encounterId));
    this.ws = socket;

    socket.onopen = () => {
      this.reconnectAttempts = 0;
      this.onStateChange('connected');
    };

    socket.onmessage = (event: MessageEvent) => {
      try {
        const parsed = JSON.parse(String(event.data)) as StreamServerEvent;
        this.onEvent(parsed);
      } catch {
        // Ignore non-JSON frames.
      }
    };

    socket.onerror = () => {
      this.onStateChange('error');
    };

    socket.onclose = () => {
      this.ws = null;
      if (this.intentionallyClosed) {
        this.onStateChange('disconnected');
        return;
      }

      if (this.reconnectAttempts < this.maxReconnectAttempts) {
        this.reconnectAttempts += 1;
        this.onStateChange('reconnecting');
        this.reconnectTimer = setTimeout(() => {
          this.openSocket();
        }, this.reconnectDelayMs * this.reconnectAttempts);
      } else {
        this.onStateChange('disconnected');
      }
    };
  }

  sendJson(payload: Record<string, unknown>): boolean {
    if (!this.ws || this.ws.readyState !== 1) {
      return false;
    }
    this.ws.send(JSON.stringify(payload));
    return true;
  }

  close(): void {
    this.intentionallyClosed = true;
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.onStateChange('disconnected');
  }
}
