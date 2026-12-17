import { useCallback, useEffect, useRef, useState } from 'react';

export type CameraPermissionState =
  | 'idle'
  | 'requesting'
  | 'granted'
  | 'denied'
  | 'unavailable';

export interface UseCameraResult {
  stream: MediaStream | null;
  permissionState: CameraPermissionState;
  errorMessage: string | null;
  stopCamera: () => void;
}

function stopStreamTracks(stream: MediaStream | null): void {
  if (!stream) return;
  for (const track of stream.getTracks()) {
    track.stop();
  }
}

export function useCamera(isActive: boolean): UseCameraResult {
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [permissionState, setPermissionState] =
    useState<CameraPermissionState>('idle');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const stopCamera = useCallback(() => {
    stopStreamTracks(streamRef.current);
    streamRef.current = null;
    setStream(null);
  }, []);

  useEffect(() => {
    if (!isActive) {
      stopCamera();
      setPermissionState('idle');
      setErrorMessage(null);
      return;
    }

    if (
      typeof navigator === 'undefined' ||
      !navigator.mediaDevices ||
      typeof navigator.mediaDevices.getUserMedia !== 'function'
    ) {
      setPermissionState('unavailable');
      setErrorMessage(
        'Camera API is unavailable in this browser. Use synthetic image upload below.'
      );
      return;
    }

    let cancelled = false;
    setPermissionState('requesting');
    setErrorMessage(null);

    navigator.mediaDevices
      .getUserMedia({ video: true, audio: false })
      .then((mediaStream) => {
        if (cancelled) {
          stopStreamTracks(mediaStream);
          return;
        }
        streamRef.current = mediaStream;
        setStream(mediaStream);
        setPermissionState('granted');
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        const name = error instanceof Error ? error.name : '';
        if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
          setPermissionState('denied');
          setErrorMessage(
            'Camera permission was denied. You can still upload a synthetic image below.'
          );
        } else {
          setPermissionState('unavailable');
          setErrorMessage(
            'No camera device is available. You can still upload a synthetic image below.'
          );
        }
      });

    return () => {
      cancelled = true;
      stopCamera();
    };
  }, [isActive, stopCamera]);

  return {
    stream,
    permissionState,
    errorMessage,
    stopCamera,
  };
}
