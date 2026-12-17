"""Doctor authentication REST API router and dependencies."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query
from fastapi.requests import HTTPConnection

from app.schemas.auth import (
    AuthConfigResponse,
    AuthSessionResponse,
    DoctorProfile,
    GoogleAuthRequest,
)
from app.services.auth_service import AuthError, AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def get_auth_service(connection: HTTPConnection) -> AuthService:
    """Resolve the application-scoped AuthService."""
    return connection.app.state.auth_service


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AuthError("Invalid Authorization header format.", code="INVALID_AUTH_HEADER")
    return token.strip()


def get_current_doctor(
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    authorization: Annotated[str | None, Header()] = None,
) -> DoctorProfile:
    """Require a valid bearer session token and return the authenticated doctor."""
    token = _extract_bearer_token(authorization)
    if not token:
        raise AuthError("Authentication required.", code="AUTH_REQUIRED")
    return auth_service.verify_session_token(token)


def get_optional_doctor(
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    authorization: Annotated[str | None, Header()] = None,
    token: Annotated[str | None, Query()] = None,
) -> DoctorProfile | None:
    """Return authenticated doctor if present; enforce auth only when AUTH_REQUIRED=true."""
    bearer_token = _extract_bearer_token(authorization) or (
        token.strip() if token and token.strip() else None
    )
    if not bearer_token:
        if auth_service.auth_required:
            raise AuthError("Doctor sign-in is required.", code="AUTH_REQUIRED")
        return None
    return auth_service.verify_session_token(bearer_token)


@router.get("/config", response_model=AuthConfigResponse)
def get_auth_config(
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthConfigResponse:
    """Return public Google Sign-In configuration."""
    return AuthConfigResponse(
        auth_required=auth_service.auth_required,
        google_client_id=auth_service.google_client_id,
    )


@router.post("/google", response_model=AuthSessionResponse)
def authenticate_with_google(
    payload: GoogleAuthRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthSessionResponse:
    """Verify a Google ID token and issue a DocLens AI bearer session."""
    doctor = auth_service.verify_google_id_token(payload.id_token)
    token, expires_in = auth_service.create_session_token(doctor)
    return AuthSessionResponse(
        access_token=token,
        expires_in=expires_in,
        doctor=doctor,
    )


@router.get("/me", response_model=DoctorProfile)
def get_me(
    doctor: Annotated[DoctorProfile, Depends(get_current_doctor)],
) -> DoctorProfile:
    """Return the currently authenticated doctor's profile."""
    return doctor


@router.post("/logout")
def logout() -> dict[str, str]:
    """Stateless logout acknowledgement for client token cleanup."""
    return {"status": "ok"}
