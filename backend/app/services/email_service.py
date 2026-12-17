"""Email delivery service for sending consultation PDF reports via Google Mail."""

from __future__ import annotations

import base64
import json
import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path

import httpx

from app.core.config import Settings
from app.core.logging import log_event
from app.schemas.encounter import EncounterResponse

GMAIL_SMTP_HOST = "smtp.gmail.com"
GMAIL_SMTP_PORT = 587
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"

logger = logging.getLogger("app.services.email")


class EmailDeliveryError(Exception):
    """Raised when sending an email report fails."""


@dataclass
class SentEmailRecord:
    """In-memory record of a mock-dispatched email for testing/offline dev."""

    recipient: str
    subject: str
    filename: str
    pdf_bytes: bytes


class EmailService:
    """Sends consultation PDF reports via Gmail OAuth2, Gmail SMTP, or mock mode."""

    def __init__(
        self,
        settings: Settings,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._settings = settings
        self._http_client = http_client
        self.mock_outbox: list[SentEmailRecord] = []

    def _build_message(
        self,
        encounter: EncounterResponse,
        pdf_bytes: bytes,
        sender_email: str,
        recipient: str,
    ) -> EmailMessage:
        subject = f"DocLens AI Consultation Report — Patient {encounter.patient_id}"
        filename = f"consultation-report-{encounter.patient_id}.pdf"
        body = (
            f"Hello {encounter.doctor_name or 'Doctor'},\n\n"
            f"Attached is the consultation summary PDF for synthetic Patient ID "
            f"{encounter.patient_id} (Encounter {encounter.encounter_id}).\n\n"
            "Safety Notice: Demo only — synthetic data. Not for diagnosis or treatment.\n"
        )
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{self._settings.gmail_from_name} <{sender_email}>"
        msg["To"] = recipient
        msg.set_content(body)
        msg.add_attachment(
            pdf_bytes,
            maintype="application",
            subtype="pdf",
            filename=filename,
        )
        return msg

    def _load_token_file(self) -> dict[str, str]:
        raw_path = (self._settings.google_oauth_token_file or "").strip()
        if not raw_path:
            return {}
        candidate = Path(raw_path)
        if not candidate.is_absolute() and not candidate.exists():
            repo_candidate = Path(__file__).resolve().parents[3] / raw_path
            if repo_candidate.exists():
                candidate = repo_candidate
        if not candidate.exists():
            return {}
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _resolve_oauth_access_token(self, encounter_id: str) -> str:
        token_data = self._load_token_file()
        refresh_token = (
            self._settings.google_oauth_refresh_token
            or token_data.get("refresh_token")
            or ""
        ).strip()
        client_id = (
            self._settings.google_oauth_client_id
            or self._settings.google_client_id
            or token_data.get("client_id")
            or ""
        ).strip()
        client_secret = (
            self._settings.google_oauth_client_secret
            or token_data.get("client_secret")
            or ""
        ).strip()

        if refresh_token and client_id and client_secret:
            client = self._http_client or httpx.Client(timeout=15.0)
            should_close = self._http_client is None
            try:
                resp = client.post(
                    GOOGLE_TOKEN_URL,
                    data={
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "refresh_token": refresh_token,
                        "grant_type": "refresh_token",
                    },
                )
            except httpx.HTTPError as exc:
                log_event(
                    logger,
                    logging.ERROR,
                    "email_failed",
                    "Failed to refresh Google OAuth token",
                    provider="gmail_oauth",
                    encounter_id=encounter_id,
                    error_code=type(exc).__name__,
                )
                raise EmailDeliveryError("OAuth token refresh failed.") from exc
            finally:
                if should_close:
                    client.close()

            if resp.status_code != 200:
                log_event(
                    logger,
                    logging.ERROR,
                    "email_failed",
                    "Google OAuth token refresh rejected",
                    provider="gmail_oauth",
                    encounter_id=encounter_id,
                    error_code=f"HTTP_{resp.status_code}",
                )
                raise EmailDeliveryError(
                    f"Google OAuth token refresh returned HTTP {resp.status_code}."
                )
            access_token = str(resp.json().get("access_token") or "").strip()
            if access_token:
                return access_token

        static_token = str(
            token_data.get("token") or token_data.get("access_token") or ""
        ).strip()
        if static_token:
            return static_token

        log_event(
            logger,
            logging.ERROR,
            "email_failed",
            "Gmail OAuth credentials or token.json not configured",
            provider="gmail_oauth",
            encounter_id=encounter_id,
            error_code="OAUTH_NOT_CONFIGURED",
        )
        raise EmailDeliveryError(
            "Gmail OAuth requires GOOGLE_OAUTH_REFRESH_TOKEN or a valid token.json."
        )

    def _send_via_gmail_oauth(
        self,
        encounter: EncounterResponse,
        pdf_bytes: bytes,
        recipient: str,
    ) -> None:
        sender = (
            self._settings.owner_email
            or self._settings.gmail_smtp_user
            or recipient
        ).strip()
        msg = self._build_message(encounter, pdf_bytes, sender, recipient)
        access_token = self._resolve_oauth_access_token(str(encounter.encounter_id))
        raw_b64 = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")

        client = self._http_client or httpx.Client(timeout=20.0)
        should_close = self._http_client is None
        try:
            resp = client.post(
                GMAIL_SEND_URL,
                headers={"Authorization": f"Bearer {access_token}"},
                json={"raw": raw_b64},
            )
        except httpx.HTTPError as exc:
            log_event(
                logger,
                logging.ERROR,
                "email_failed",
                "Failed to send consultation report via Gmail OAuth API",
                provider="gmail_oauth",
                encounter_id=str(encounter.encounter_id),
                error_code=type(exc).__name__,
            )
            raise EmailDeliveryError(
                f"Gmail OAuth delivery failed: {type(exc).__name__}"
            ) from exc
        finally:
            if should_close:
                client.close()

        if resp.status_code >= 400:
            log_event(
                logger,
                logging.ERROR,
                "email_failed",
                "Gmail OAuth API rejected email send",
                provider="gmail_oauth",
                encounter_id=str(encounter.encounter_id),
                error_code=f"HTTP_{resp.status_code}",
            )
            raise EmailDeliveryError(
                f"Gmail OAuth send returned HTTP {resp.status_code}."
            )

        log_event(
            logger,
            logging.INFO,
            "email_sent",
            "Consultation report emailed via Gmail OAuth API",
            provider="gmail_oauth",
            encounter_id=str(encounter.encounter_id),
            patient_id=encounter.patient_id,
        )

    def send_encounter_report(
        self,
        encounter: EncounterResponse,
        pdf_bytes: bytes,
    ) -> None:
        """Send the PDF report to encounter.doctor_email."""
        recipient = (encounter.doctor_email or "").strip()
        if not recipient:
            raise EmailDeliveryError("No doctor email is associated with this encounter.")

        if self._settings.email_provider == "mock":
            subject = f"DocLens AI Consultation Report — Patient {encounter.patient_id}"
            filename = f"consultation-report-{encounter.patient_id}.pdf"
            self.mock_outbox.append(
                SentEmailRecord(
                    recipient=recipient,
                    subject=subject,
                    filename=filename,
                    pdf_bytes=pdf_bytes,
                )
            )
            log_event(
                logger,
                logging.INFO,
                "email_sent",
                "Mock consultation report email recorded",
                provider="mock",
                encounter_id=str(encounter.encounter_id),
                patient_id=encounter.patient_id,
            )
            return

        if self._settings.email_provider == "gmail_oauth":
            self._send_via_gmail_oauth(encounter, pdf_bytes, recipient)
            return

        smtp_user = (
            self._settings.gmail_smtp_user or self._settings.owner_email or ""
        ).strip()
        smtp_password = (self._settings.gmail_smtp_app_password or "").strip()
        if not smtp_user or not smtp_password:
            log_event(
                logger,
                logging.ERROR,
                "email_failed",
                "Gmail SMTP credentials not configured",
                provider="gmail_smtp",
                encounter_id=str(encounter.encounter_id),
                error_code="SMTP_NOT_CONFIGURED",
            )
            raise EmailDeliveryError(
                "GMAIL_SMTP_USER and GMAIL_SMTP_APP_PASSWORD must be configured."
            )

        msg = self._build_message(encounter, pdf_bytes, smtp_user, recipient)
        try:
            with smtplib.SMTP(GMAIL_SMTP_HOST, GMAIL_SMTP_PORT, timeout=20) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(smtp_user, smtp_password)
                server.send_message(msg)
            log_event(
                logger,
                logging.INFO,
                "email_sent",
                "Consultation report emailed via Gmail SMTP",
                provider="gmail_smtp",
                encounter_id=str(encounter.encounter_id),
                patient_id=encounter.patient_id,
            )
        except (smtplib.SMTPException, OSError) as exc:
            log_event(
                logger,
                logging.ERROR,
                "email_failed",
                "Failed to send consultation report via Gmail SMTP",
                provider="gmail_smtp",
                encounter_id=str(encounter.encounter_id),
                error_code=type(exc).__name__,
            )
            raise EmailDeliveryError(f"Gmail SMTP delivery failed: {type(exc).__name__}") from exc
