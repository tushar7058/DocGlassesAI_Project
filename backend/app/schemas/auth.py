"""Authentication schemas for Google Sign-In doctor sessions."""

from typing import Literal

from pydantic import BaseModel, Field


class DoctorProfile(BaseModel):
    """Authenticated doctor profile extracted from Google ID token."""

    email: str
    name: str
    picture: str | None = None
    sub: str | None = None


class GoogleAuthRequest(BaseModel):
    """Request payload containing a Google Identity Services ID token."""

    id_token: str = Field(min_length=10)


class AuthSessionResponse(BaseModel):
    """Signed bearer session returned after Google Sign-In."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    doctor: DoctorProfile


class AuthConfigResponse(BaseModel):
    """Public auth configuration exposed to the frontend."""

    auth_required: bool
    google_client_id: str | None = None
