export type ProviderMode = 'mock' | 'local' | 'cloud';

export interface SingleProviderStatus {
  name: string;
  mode: ProviderMode;
  status: 'ready' | 'unavailable';
}

export interface ProvidersStatusResponse {
  profile: ProviderMode | 'mixed';
  sequential_inference: boolean;
  stt: SingleProviderStatus;
  vision: SingleProviderStatus;
  ocr: SingleProviderStatus;
  llm: SingleProviderStatus;
}
