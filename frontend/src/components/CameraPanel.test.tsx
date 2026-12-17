import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CameraPanel } from './CameraPanel';

describe('CameraPanel', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('captures a frame when camera permission is granted', async () => {
    const mockStream = {
      getTracks: () => [{ stop: vi.fn() }],
    } as unknown as MediaStream;

    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: vi.fn().mockResolvedValue(mockStream) },
    });

    const onSubmitImage = vi.fn().mockResolvedValue(undefined);
    const captureFrame = vi
      .fn()
      .mockResolvedValue(new Blob(['jpeg-bytes'], { type: 'image/jpeg' }));

    render(
      <CameraPanel
        isEncounterActive={true}
        isUploading={false}
        onSubmitImage={onSubmitImage}
        captureFrame={captureFrame}
      />
    );

    const captureBtn = await screen.findByRole('button', {
      name: 'Capture Frame',
    });
    await waitFor(() => {
      expect(captureBtn).toBeEnabled();
    });

    fireEvent.click(captureBtn);

    await waitFor(() => {
      expect(onSubmitImage).toHaveBeenCalledTimes(1);
    });
    expect(onSubmitImage.mock.calls[0][1]).toBe('webcam_capture');
  });

  it('shows fallback notice and allows synthetic file upload when permission is denied', async () => {
    const deniedError = new Error('Denied');
    deniedError.name = 'NotAllowedError';

    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: vi.fn().mockRejectedValue(deniedError) },
    });

    const onSubmitImage = vi.fn().mockResolvedValue(undefined);

    render(
      <CameraPanel
        isEncounterActive={true}
        isUploading={false}
        onSubmitImage={onSubmitImage}
      />
    );

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(/permission was denied/i);
    });

    const input = screen.getByLabelText(/Upload Synthetic Image/i);
    const file = new File(['png-data'], 'synthetic.png', { type: 'image/png' });
    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => {
      expect(onSubmitImage).toHaveBeenCalledWith(file, 'user_upload', 'synthetic.png');
    });
  });

  it('rejects unsupported file types client-side without calling onSubmitImage', async () => {
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: vi.fn().mockRejectedValue(new Error('No cam')) },
    });

    const onSubmitImage = vi.fn().mockResolvedValue(undefined);

    render(
      <CameraPanel
        isEncounterActive={true}
        isUploading={false}
        onSubmitImage={onSubmitImage}
      />
    );

    const input = screen.getByLabelText(/Upload Synthetic Image/i);
    const badFile = new File(['pdf-data'], 'report.pdf', {
      type: 'application/pdf',
    });
    fireEvent.change(input, { target: { files: [badFile] } });

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(
        /Unsupported image format/i
      );
    });
    expect(onSubmitImage).not.toHaveBeenCalled();
  });

  it('submits synthetic PDF document via Upload Synthetic Report control', async () => {
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: vi.fn().mockRejectedValue(new Error('No cam')) },
    });

    const onSubmitDocument = vi.fn().mockResolvedValue(undefined);

    render(
      <CameraPanel
        isEncounterActive={true}
        isUploading={false}
        onSubmitImage={vi.fn()}
        onSubmitDocument={onSubmitDocument}
      />
    );

    const docInput = screen.getByLabelText(/Upload Synthetic Report/i);
    const pdfFile = new File(['%PDF-1.4'], 'lab.pdf', {
      type: 'application/pdf',
    });
    fireEvent.change(docInput, { target: { files: [pdfFile] } });

    await waitFor(() => {
      expect(onSubmitDocument).toHaveBeenCalledWith(pdfFile, 'lab.pdf');
    });
  });
});
