"""Tests for synthetic Patient ID, PDF report generation, and Gmail SMTP delivery."""

from __future__ import annotations

import httpx
import pymupdf
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.schemas.auth import DoctorProfile
from app.services.email_service import EmailService


def test_end_visit_generates_pdf_report_and_emails_signed_in_doctor() -> None:
    app = create_app()
    email_service = EmailService(Settings(_env_file=None, email_provider="mock"))
    app.state.email_service = email_service
    client = TestClient(app)

    token, _ = app.state.auth_service.create_session_token(
        DoctorProfile(email="dr.lin@example.com", name="Dr. Lin")
    )
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/api/v1/encounters",
        json={"patient_id": "DEMO-PAT-777"},
        headers=headers,
    )
    assert created.status_code == 201
    enc_data = created.json()
    enc_id = enc_data["encounter_id"]
    assert enc_data["patient_id"] == "DEMO-PAT-777"
    assert enc_data["doctor_email"] == "dr.lin@example.com"

    assert client.post(f"/api/v1/encounters/{enc_id}/start", headers=headers).status_code == 200

    # Upload an image so evidence_items is non-empty during PDF generation
    png_header = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    img_resp = client.post(
        f"/api/v1/encounters/{enc_id}/images",
        headers=headers,
        files={"file": ("sample.png", png_header, "image/png")},
        data={"source": "user_upload"},
    )
    assert img_resp.status_code == 201

    ended = client.post(f"/api/v1/encounters/{enc_id}/end", headers=headers)
    assert ended.status_code == 200
    assert ended.json()["email_delivery_status"] in {"queued", "sent"}

    # TestClient runs BackgroundTasks synchronously before returning response
    assert len(email_service.mock_outbox) == 1
    sent = email_service.mock_outbox[0]
    assert sent.recipient == "dr.lin@example.com"
    assert "DEMO-PAT-777" in sent.subject
    assert sent.filename == "consultation-report-DEMO-PAT-777.pdf"
    assert sent.pdf_bytes.startswith(b"%PDF")

    # Verify PDF content via PyMuPDF
    pdf_doc = pymupdf.open(stream=sent.pdf_bytes, filetype="pdf")
    full_text = "\n".join(page.get_text() for page in pdf_doc)
    pdf_doc.close()
    assert "DEMO-PAT-777" in full_text
    assert "Dr. Lin (dr.lin@example.com)" in full_text
    assert "Chief Complaint" in full_text

    # Verify GET /report.pdf endpoint
    dl = client.get(f"/api/v1/encounters/{enc_id}/report.pdf", headers=headers)
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"
    assert dl.content.startswith(b"%PDF")


def test_gmail_smtp_uses_starttls_and_attaches_pdf(monkeypatch) -> None:
    sent_calls: list[dict[str, object]] = []

    class FakeSMTP:
        def __init__(self, host: str, port: int, timeout: int = 20) -> None:
            sent_calls.append({"host": host, "port": port, "timeout": timeout})

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def ehlo(self) -> None:
            sent_calls.append({"ehlo": True})

        def starttls(self) -> None:
            sent_calls.append({"starttls": True})

        def login(self, user: str, password: str) -> None:
            sent_calls.append({"login_user": user, "password_len": len(password)})

        def send_message(self, msg) -> None:
            sent_calls.append(
                {
                    "to": msg["To"],
                    "subject": msg["Subject"],
                    "attachments": [att.get_filename() for att in msg.iter_attachments()],
                }
            )

    monkeypatch.setattr("app.services.email_service.smtplib.SMTP", FakeSMTP)

    app = create_app()
    app.state.email_service = EmailService(
        Settings(
            _env_file=None,
            email_provider="gmail_smtp",
            gmail_smtp_user="clinic@gmail.com",
            gmail_smtp_app_password="abcd efgh ijkl mnop",
        )
    )
    client = TestClient(app)
    token, _ = app.state.auth_service.create_session_token(
        DoctorProfile(email="doctor.target@example.com", name="Dr. Target")
    )
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/api/v1/encounters",
        json={"patient_id": "DEMO-PAT-909"},
        headers=headers,
    )
    enc_id = created.json()["encounter_id"]
    client.post(f"/api/v1/encounters/{enc_id}/start", headers=headers)
    ended = client.post(f"/api/v1/encounters/{enc_id}/end", headers=headers)
    assert ended.status_code == 200

    assert {"host": "smtp.gmail.com", "port": 587, "timeout": 20} in sent_calls
    assert {"starttls": True} in sent_calls
    assert {"login_user": "clinic@gmail.com", "password_len": 19} in sent_calls
    assert {
        "to": "doctor.target@example.com",
        "subject": "DocLens AI Consultation Report — Patient DEMO-PAT-909",
        "attachments": ["consultation-report-DEMO-PAT-909.pdf"],
    } in sent_calls


def test_gmail_oauth_refreshes_token_and_sends_pdf() -> None:
    calls: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://oauth2.googleapis.com/token":
            calls.append({"token_refresh": True})
            return httpx.Response(200, json={"access_token": "fresh-access-tok"})
        if str(request.url) == "https://gmail.googleapis.com/gmail/v1/users/me/messages/send":
            calls.append(
                {
                    "gmail_send": True,
                    "auth": request.headers.get("Authorization"),
                    "has_raw": b'"raw"' in request.content,
                }
            )
            return httpx.Response(200, json={"id": "msg-123"})
        return httpx.Response(404)

    settings = Settings(
        _env_file=None,
        email_provider="gmail_oauth",
        google_oauth_client_id="oauth-cid",
        google_oauth_client_secret="oauth-csecret",
        google_oauth_refresh_token="refresh-tok",
        owner_email="owner@example.com",
    )
    app = create_app()
    app.state.email_service = EmailService(
        settings,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    client = TestClient(app)
    token, _ = app.state.auth_service.create_session_token(
        DoctorProfile(email="dr.oauth@example.com", name="Dr. OAuth")
    )
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/api/v1/encounters",
        json={"patient_id": "DEMO-PAT-321"},
        headers=headers,
    )
    enc_id = created.json()["encounter_id"]
    client.post(f"/api/v1/encounters/{enc_id}/start", headers=headers)
    ended = client.post(f"/api/v1/encounters/{enc_id}/end", headers=headers)
    assert ended.status_code == 200
    assert {"token_refresh": True} in calls
    assert {
        "gmail_send": True,
        "auth": "Bearer fresh-access-tok",
        "has_raw": True,
    } in calls


def test_google_oauth_client_id_alias_populates_google_client_id(monkeypatch) -> None:
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_ID", "alias-oauth-client-id")
    settings = Settings(_env_file=None)
    assert settings.google_client_id == "alias-oauth-client-id"
