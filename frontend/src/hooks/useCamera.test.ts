import { renderHook, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { useCamera } from './useCamera';

function createMockStream(stopSpy: ReturnType<typeof vi.fn>): MediaStream {
  const track = { stop: stopSpy } as unknown as MediaStreamTrack;
  return {
    getTracks: () => [track],
  } as unknown as MediaStream;
}

describe('useCamera', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('requests camera when active and stops tracks on deactivate and unmount', async () => {
    const stopSpy = vi.fn();
    const mockStream = createMockStream(stopSpy);
    const getUserMedia = vi.fn().mockResolvedValue(mockStream);

    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia },
    });

    const { result, rerender, unmount } = renderHook(
      ({ active }) => useCamera(active),
      { initialProps: { active: true } }
    );

    await waitFor(() => {
      expect(result.current.permissionState).toBe('granted');
    });
    expect(result.current.stream).toBe(mockStream);

    rerender({ active: false });
    expect(stopSpy).toHaveBeenCalledTimes(1);
    expect(result.current.stream).toBeNull();

    unmount();
    expect(stopSpy).toHaveBeenCalledTimes(1);
  });

  it('sets denied state when permission is rejected', async () => {
    const deniedError = new Error('Permission denied');
    deniedError.name = 'NotAllowedError';
    const getUserMedia = vi.fn().mockRejectedValue(deniedError);

    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia },
    });

    const { result } = renderHook(() => useCamera(true));

    await waitFor(() => {
      expect(result.current.permissionState).toBe('denied');
    });
    expect(result.current.errorMessage).toMatch(/permission was denied/i);
  });
});
