export interface DoctorProfile {
  email: string;
  name: string;
  picture?: string | null;
  sub?: string | null;
}

export interface AuthSessionResponse {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
  doctor: DoctorProfile;
}

export interface AuthConfigResponse {
  auth_required: boolean;
  google_client_id: string | null;
}
