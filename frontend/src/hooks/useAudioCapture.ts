import { useCallback, useEffect, useRef, useState } from 'react';

export type MicPermissionState =
  | 'idle'
  | 'requesting'
  | 'granted'
  | 'denied'
  | 'unavailable';

export interface UseAudioCaptureOptions {
  isActive: boolean;
  onAudioChunk: (sequence: number, base64Data: string) => void;
  onAudioStart?: () => void;
  onAudioStop?: () => void;
}

export interface UseAudioCaptureResult {
  permissionState: MicPermissionState;
  errorMessage: string | null;
}

async function blobToBase64(blob: Blob): Promise<string> {
  const buffer = await blob.arrayBuffer();
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.byteLength; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

export function useAudioCapture({
  isActive,
  onAudioChunk,
  onAudioStart,
  onAudioStop,
}: UseAudioCaptureOptions): UseAudioCaptureResult {
  const [permissionState, setPermissionState] =
    useState<MicPermissionState>('idle');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const streamRef = useRef<MediaStream | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const sequenceRef = useRef(0);

  const onChunkRef = useRef(onAudioChunk);
  onChunkRef.current = onAudioChunk;
  const onStartRef = useRef(onAudioStart);
  onStartRef.current = onAudioStart;
  const onStopRef = useRef(onAudioStop);
  onStopRef.current = onAudioStop;

  const stopAudio = useCallback(() => {
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      try {
        recorderRef.current.stop();
      } catch {
        // Ignore recorder stop errors during teardown.
      }
    }
    recorderRef.current = null;

    if (streamRef.current) {
      for (const track of streamRef.current.getTracks()) {
        track.stop();
      }
      streamRef.current = null;
      onStopRef.current?.();
    }
  }, []);

  useEffect(() => {
    if (!isActive) {
      stopAudio();
      setPermissionState('idle');
      setErrorMessage(null);
      return;
    }

    if (
      typeof navigator === 'undefined' ||
      !navigator.mediaDevices ||
      typeof navigator.mediaDevices.getUserMedia !== 'function' ||
      typeof MediaRecorder === 'undefined'
    ) {
      setPermissionState('unavailable');
      setErrorMessage(
        'Microphone capture is unavailable in this browser environment.'
      );
      return;
    }

    let cancelled = false;
    setPermissionState('requesting');
    setErrorMessage(null);

    navigator.mediaDevices
      .getUserMedia({ audio: true, video: false })
      .then((mediaStream) => {
        if (cancelled) {
          for (const track of mediaStream.getTracks()) {
            track.stop();
          }
          return;
        }
        streamRef.current = mediaStream;
        setPermissionState('granted');
        onStartRef.current?.();

        const recorder = new MediaRecorder(mediaStream);
        recorderRef.current = recorder;

        recorder.ondataavailable = (event: BlobEvent) => {
          if (!event.data || event.data.size === 0) return;
          const seq = sequenceRef.current;
          sequenceRef.current += 1;
          void blobToBase64(event.data).then((encoded) => {
            onChunkRef.current(seq, encoded);
          });
        };

        recorder.start(1500);
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        const name = error instanceof Error ? error.name : '';
        if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
          setPermissionState('denied');
          setErrorMessage(
            'Microphone permission was denied. Audio transcription is disabled.'
          );
        } else {
          setPermissionState('unavailable');
          setErrorMessage(
            'No microphone device is available. Audio transcription is disabled.'
          );
        }
      });

    return () => {
      cancelled = true;
      stopAudio();
    };
  }, [isActive, stopAudio]);

  return { permissionState, errorMessage };
}
