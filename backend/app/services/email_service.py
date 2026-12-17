"""Email delivery service for sending consultation PDF reports via Google Gmail SMTP."""

from __future__ import annotations

import logging
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import Settings
from app.core.logging import log_event
from app.schemas.encounter import EncounterResponse

GMAIL_SMTP_HOST = "smtp.gmail.com"
GMAIL_SMTP_PORT = 587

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
    """Sends consultation PDF reports via Google Gmail SMTP or mock mode."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.mock_outbox: list[SentEmailRecord] = []

    def send_encounter_report(
        self,
        encounter: EncounterResponse,
        pdf_bytes: bytes,
    ) -> None:
        """Send the PDF report to encounter.doctor_email."""
        recipient = (encounter.doctor_email or "").strip()
        if not recipient:
            raise EmailDeliveryError("No doctor email is associated with this encounter.")

        subject = (
            f"DocLens AI Consultation Report — Patient {encounter.patient_id}"
        )
        filename = f"consultation-report-{encounter.patient_id}.pdf"
        body = (
            f"Hello {encounter.doctor_name or 'Doctor'},\n\n"
            f"Attached is the consultation summary PDF for synthetic Patient ID "
            f"{encounter.patient_id} (Encounter {encounter.encounter_id}).\n\n"
            "Safety Notice: Demo only — synthetic data. Not for diagnosis or treatment.\n"
        )

        if self._settings.email_provider == "mock":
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

        smtp_user = (self._settings.gmail_smtp_user or "").strip()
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

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = f"{self._settings.gmail_from_name} <{smtp_user}>"
        msg["To"] = recipient
        msg.set_content(body)
        msg.add_attachment(
            pdf_bytes,
            maintype="application",
            subtype="pdf",
            filename=filename,
        )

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
