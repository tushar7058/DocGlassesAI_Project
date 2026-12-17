"""Google ID token verification and stateless HMAC session tokens."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import time

import httpx

from app.core.config import Settings
from app.core.logging import log_event
from app.schemas.auth import DoctorProfile

GOOGLE_TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
logger = logging.getLogger("app.services.auth")


class AuthError(Exception):
    """Raised when Google ID token or bearer session validation fails."""

    def __init__(self, message: str, code: str = "UNAUTHORIZED") -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


class AuthService:
    """Verifies Google ID tokens and manages signed doctor session tokens."""

    def __init__(
        self,
        settings: Settings,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._settings = settings
        self._http_client = http_client

    @property
    def auth_required(self) -> bool:
        return self._settings.auth_required

    @property
    def google_client_id(self) -> str | None:
        return self._settings.google_client_id

    def verify_google_id_token(self, id_token: str) -> DoctorProfile:
        """Verify a Google ID token via Google's tokeninfo endpoint."""
        expected_aud = (self._settings.google_client_id or "").strip()
        if not expected_aud:
            raise AuthError(
                "Google Sign-In is not configured (GOOGLE_CLIENT_ID missing).",
                code="AUTH_NOT_CONFIGURED",
            )

        client = self._http_client or httpx.Client(timeout=10.0)
        should_close = self._http_client is None
        try:
            response = client.get(GOOGLE_TOKENINFO_URL, params={"id_token": id_token})
        except httpx.HTTPError as exc:
            log_event(
                logger,
                logging.WARNING,
                "google_auth_network_error",
                "Failed to contact Google token verification endpoint",
                error_code=type(exc).__name__,
            )
            raise AuthError("Unable to verify Google token.", code="GOOGLE_AUTH_FAILED") from exc
        finally:
            if should_close:
                client.close()

        if response.status_code != 200:
            raise AuthError("Invalid or expired Google ID token.", code="INVALID_GOOGLE_TOKEN")

        payload = response.json()
        if payload.get("aud") != expected_aud:
            raise AuthError("Google token audience mismatch.", code="INVALID_GOOGLE_TOKEN")

        email_verified = str(payload.get("email_verified", "")).lower() == "true"
        email = str(payload.get("email", "")).strip()
        if not email or not email_verified:
            raise AuthError("Google account email is not verified.", code="EMAIL_NOT_VERIFIED")

        exp_raw = payload.get("exp")
        try:
            exp = int(exp_raw)
        except (TypeError, ValueError) as exc:
            raise AuthError("Google token missing expiration.", code="INVALID_GOOGLE_TOKEN") from exc
        if exp <= int(time.time()):
            raise AuthError("Google ID token has expired.", code="EXPIRED_GOOGLE_TOKEN")

        name = str(payload.get("name") or email).strip()
        picture = payload.get("picture")
        sub = payload.get("sub")
        doctor = DoctorProfile(email=email, name=name, picture=picture, sub=sub)
        log_event(
            logger,
            logging.INFO,
            "doctor_authenticated",
            "Doctor signed in via Google",
            provider="google",
        )
        return doctor

    def create_session_token(self, doctor: DoctorProfile) -> tuple[str, int]:
        """Issue an HMAC-SHA256 signed session token for a verified doctor."""
        ttl = max(60, int(self._settings.session_ttl_seconds))
        exp = int(time.time()) + ttl
        body = {
            "email": doctor.email,
            "name": doctor.name,
            "picture": doctor.picture,
            "sub": doctor.sub,
            "exp": exp,
        }
        payload_b64 = _b64url_encode(
            json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8")
        )
        sig = hmac.new(
            self._settings.auth_secret_key.encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        return f"{payload_b64}.{_b64url_encode(sig)}", ttl

    def verify_session_token(self, token: str) -> DoctorProfile:
        """Validate an HMAC-SHA256 signed session token and return DoctorProfile."""
        parts = token.split(".")
        if len(parts) != 2:
            raise AuthError("Malformed session token.", code="INVALID_SESSION_TOKEN")

        payload_b64, sig_b64 = parts
        expected_sig = hmac.new(
            self._settings.auth_secret_key.encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        try:
            actual_sig = _b64url_decode(sig_b64)
        except Exception as exc:
            raise AuthError("Malformed session signature.", code="INVALID_SESSION_TOKEN") from exc

        if not hmac.compare_digest(expected_sig, actual_sig):
            raise AuthError("Invalid session signature.", code="INVALID_SESSION_TOKEN")

        try:
            payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        except Exception as exc:
            raise AuthError("Invalid session payload.", code="INVALID_SESSION_TOKEN") from exc

        if int(payload.get("exp", 0)) <= int(time.time()):
            raise AuthError("Session token has expired.", code="EXPIRED_SESSION_TOKEN")

        email = str(payload.get("email", "")).strip()
        if not email:
            raise AuthError("Session token missing doctor email.", code="INVALID_SESSION_TOKEN")

        return DoctorProfile(
            email=email,
            name=str(payload.get("name") or email),
            picture=payload.get("picture"),
            sub=payload.get("sub"),
        )
