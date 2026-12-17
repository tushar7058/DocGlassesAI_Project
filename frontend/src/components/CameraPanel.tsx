import { type ChangeEvent, useEffect, useRef, useState } from 'react';
import { useCamera } from '../hooks/useCamera';
import {
  validateClientDocumentFile,
  validateClientImageFile,
} from '../services/mediaClient';
import type { ImageCaptureSource } from '../types/evidence';

interface CameraPanelProps {
  isEncounterActive: boolean;
  isUploading: boolean;
  onSubmitImage: (
    blob: Blob,
    source: ImageCaptureSource,
    filename: string
  ) => Promise<void>;
  onSubmitDocument?: (file: Blob, filename: string) => Promise<void>;
  captureFrame?: (video: HTMLVideoElement) => Promise<Blob>;
}

async function defaultCaptureFrame(video: HTMLVideoElement): Promise<Blob> {
  const width = video.videoWidth || 640;
  const height = video.videoHeight || 480;
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  if (!ctx) {
    throw new Error('Unable to initialize canvas context for frame capture.');
  }
  ctx.drawImage(video, 0, 0, width, height);

  return new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          reject(new Error('Failed to encode captured frame as JPEG.'));
          return;
        }
        resolve(blob);
      },
      'image/jpeg',
      0.9
    );
  });
}

export function CameraPanel({
  isEncounterActive,
  isUploading,
  onSubmitImage,
  onSubmitDocument,
  captureFrame = defaultCaptureFrame,
}: CameraPanelProps) {
  const { stream, permissionState, errorMessage } = useCamera(isEncounterActive);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;
    if ('srcObject' in video) {
      video.srcObject = stream;
    }
  }, [stream]);

  async function handleCaptureClick() {
    if (!videoRef.current || !stream) return;
    setLocalError(null);
    try {
      const blob = await captureFrame(videoRef.current);
      await onSubmitImage(blob, 'webcam_capture', 'webcam-frame.jpg');
    } catch (error: unknown) {
      setLocalError(
        error instanceof Error ? error.message : 'Failed to capture frame.'
      );
    }
  }

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    setLocalError(null);

    const validationError = validateClientImageFile(file);
    if (validationError) {
      setLocalError(validationError);
      return;
    }

    try {
      await onSubmitImage(file, 'user_upload', file.name);
    } catch (error: unknown) {
      setLocalError(
        error instanceof Error ? error.message : 'Failed to upload image.'
      );
    }
  }

  async function handleDocumentChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file || !onSubmitDocument) return;
    setLocalError(null);

    const validationError = validateClientDocumentFile(file);
    if (validationError) {
      setLocalError(validationError);
      return;
    }

    try {
      await onSubmitDocument(file, file.name);
    } catch (error: unknown) {
      setLocalError(
        error instanceof Error ? error.message : 'Failed to upload document.'
      );
    }
  }

  return (
    <section className="panel" aria-label="Visual capture panel">
      <h2>Glasses Camera Preview</h2>

      <div className="camera-preview">
        {!isEncounterActive && (
          <p className="panel__meta">
            Start or resume a synthetic visit to enable webcam preview and image
            capture.
          </p>
        )}

        {isEncounterActive && permissionState === 'requesting' && (
          <p className="panel__meta">Requesting camera permission...</p>
        )}

        {isEncounterActive && stream && (
          <video
            ref={videoRef}
            className="camera-preview__video"
            autoPlay
            playsInline
            muted
            aria-label="Live webcam preview"
          />
        )}

        {isEncounterActive &&
          (permissionState === 'denied' || permissionState === 'unavailable') && (
            <div className="camera-notice" role="status">
              <p>{errorMessage}</p>
            </div>
          )}
      </div>

      {localError && (
        <p className="camera-error" role="alert">
          {localError}
        </p>
      )}

      <div className="camera-actions">
        <button
          type="button"
          className="btn btn--primary"
          disabled={!isEncounterActive || !stream || isUploading}
          onClick={() => {
            void handleCaptureClick();
          }}
        >
          {isUploading ? 'Processing...' : 'Capture Frame'}
        </button>

        <label
          className={`btn ${!isEncounterActive || isUploading ? 'btn--disabled' : ''}`}
        >
          Upload Synthetic Image
          <input
            ref={fileInputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            disabled={!isEncounterActive || isUploading}
            onChange={(event) => {
              void handleFileChange(event);
            }}
            className="sr-only"
          />
        </label>

        {onSubmitDocument && (
          <label
            className={`btn ${!isEncounterActive || isUploading ? 'btn--disabled' : ''}`}
          >
            Upload Synthetic Report
            <input
              type="file"
              accept="application/pdf,image/jpeg,image/png"
              disabled={!isEncounterActive || isUploading}
              onChange={(event) => {
                void handleDocumentChange(event);
              }}
              className="sr-only"
            />
          </label>
        )}
      </div>
    </section>
  );
}
