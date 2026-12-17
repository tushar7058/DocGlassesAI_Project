import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { EncounterStreamClient } from './streamClient';
import type { StreamConnectionState } from '../types/transcript';

class MockWebSocket {
  static instances: MockWebSocket[] = [];
  readyState = 0;
  onopen: (() => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onerror: (() => void) | null = null;
  onclose: (() => void) | null = null;
  sent: string[] = [];

  constructor(_url: string) {
    MockWebSocket.instances.push(this);
  }

  send(data: string) {
    this.sent.push(data);
  }

  close() {
    this.readyState = 3;
    this.onclose?.();
  }

  simulateUnexpectedClose() {
    this.readyState = 3;
    this.onclose?.();
  }
}

describe('EncounterStreamClient', () => {
  beforeEach(() => {
    MockWebSocket.instances = [];
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it('bounds reconnect attempts after unexpected disconnects', () => {
    const states: StreamConnectionState[] = [];
    const client = new EncounterStreamClient({
      encounterId: 'enc-1',
      maxReconnectAttempts: 2,
      reconnectDelayMs: 100,
      onEvent: vi.fn(),
      onStateChange: (s) => states.push(s),
      webSocketFactory: (url) => new MockWebSocket(url) as unknown as WebSocket,
    });

    client.connect();
    expect(MockWebSocket.instances).toHaveLength(1);

    MockWebSocket.instances[0].simulateUnexpectedClose();
    vi.advanceTimersByTime(100);
    expect(MockWebSocket.instances).toHaveLength(2);

    MockWebSocket.instances[1].simulateUnexpectedClose();
    vi.advanceTimersByTime(200);
    expect(MockWebSocket.instances).toHaveLength(3);

    // Exhausted maxReconnectAttempts=2: should not open a 4th socket.
    MockWebSocket.instances[2].simulateUnexpectedClose();
    vi.advanceTimersByTime(1000);
    expect(MockWebSocket.instances).toHaveLength(3);
    expect(states[states.length - 1]).toBe('disconnected');

    client.close();
  });
});
