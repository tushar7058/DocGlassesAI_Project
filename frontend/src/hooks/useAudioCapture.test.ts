import { renderHook, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { useAudioCapture } from './useAudioCapture';

describe('useAudioCapture', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('grants microphone, stops tracks on deactivate/unmount, and calls onAudioStop', async () => {
    const trackStop = vi.fn();
    const mockStream = {
      getTracks: () => [{ stop: trackStop }],
    } as unknown as MediaStream;

    const recorderStart = vi.fn();
    const recorderStop = vi.fn();
    class MockMediaRecorder {
      state = 'recording';
      ondataavailable: ((event: BlobEvent) => void) | null = null;
      start = recorderStart;
      stop = recorderStop;
    }

    vi.stubGlobal('MediaRecorder', MockMediaRecorder);
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: vi.fn().mockResolvedValue(mockStream) },
    });

    const onAudioStop = vi.fn();
    const { result, rerender, unmount } = renderHook(
      ({ active }) =>
        useAudioCapture({
          isActive: active,
          onAudioChunk: vi.fn(),
          onAudioStop,
        }),
      { initialProps: { active: true } }
    );

    await waitFor(() => {
      expect(result.current.permissionState).toBe('granted');
    });
    expect(recorderStart).toHaveBeenCalled();

    rerender({ active: false });
    expect(trackStop).toHaveBeenCalledTimes(1);
    expect(onAudioStop).toHaveBeenCalledTimes(1);

    unmount();
  });

  it('handles microphone permission denied gracefully', async () => {
    const denied = new Error('Denied');
    denied.name = 'NotAllowedError';
    vi.stubGlobal('MediaRecorder', class {});
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: vi.fn().mockRejectedValue(denied) },
    });

    const { result } = renderHook(() =>
      useAudioCapture({
        isActive: true,
        onAudioChunk: vi.fn(),
      })
    );

    await waitFor(() => {
      expect(result.current.permissionState).toBe('denied');
    });
    expect(result.current.errorMessage).toMatch(/permission was denied/i);
  });
});
