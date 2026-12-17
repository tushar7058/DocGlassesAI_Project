"""Unit and integration tests for cloud/local adapters and ProviderRegistry."""

import json
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import _ENV_FILES, Settings, get_settings
from app.main import create_app
from app.orchestration.suggestion_orchestrator import InvalidModelOutputError
from app.providers.fallback import FallbackLLMProvider, FallbackSTTProvider
from app.providers.llm.gemini import GeminiLanguageModelProvider
from app.providers.llm.groq import GroqLanguageModelProvider
from app.providers.llm.ollama import OllamaLanguageModelProvider
from app.providers.ocr.gemini import GeminiOCRProvider
from app.providers.registry import ProviderRegistry
from app.providers.stt.deepgram import DeepgramSTTProvider
from app.providers.stt.elevenlabs import ElevenLabsSTTProvider
from app.providers.vision.gemini import GeminiVisionProvider
from app.providers.vision.ollama import OllamaVisionProvider
from app.schemas.context import ContextEvidenceItem, ContextSnapshot
from app.schemas.evidence import EvidenceSourceType


def _sample_snapshot() -> ContextSnapshot:
    ev_id = uuid4()
    return ContextSnapshot(
        encounter_id=uuid4(),
        transcript_items=[
            ContextEvidenceItem(
                evidence_id=ev_id,
                source_type=EvidenceSourceType.AUDIO_TRANSCRIPT,
                captured_at=datetime.now(UTC),
                summary="Itchy forearm for 3 days.",
            )
        ],
        image_items=[],
        document_items=[],
        clinician_notes=[],
        active_evidence_ids=[ev_id],
        has_sufficient_context=True,
    )


def test_settings_resolves_root_env_and_gemini_alias(monkeypatch) -> None:
    assert any(path.endswith("DocGlassesAI_Project/.env") for path in _ENV_FILES)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "alias-key")
    settings = Settings(_env_file=None)
    assert settings.google_api_key == "alias-key"


def test_runtime_provider_switching_without_keys_reports_unavailable(monkeypatch) -> None:
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    monkeypatch.setenv("DEEPGRAM_API_KEY", "")
    monkeypatch.setenv("ELEVENLABS_API_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("STT_FALLBACK_PROVIDERS", "")
    monkeypatch.setenv("VISION_FALLBACK_PROVIDERS", "")
    monkeypatch.setenv("OCR_FALLBACK_PROVIDERS", "")
    monkeypatch.setenv("LLM_FALLBACK_PROVIDERS", "")
    monkeypatch.setenv("STT_PROVIDER", "")
    monkeypatch.setenv("VISION_PROVIDER", "")
    monkeypatch.setenv("OCR_PROVIDER", "")
    monkeypatch.setenv("LLM_PROVIDER", "")
    get_settings.cache_clear()
    try:
        client = TestClient(create_app())

        cloud_resp = client.patch("/api/v1/providers", json={"profile": "cloud"})
        assert cloud_resp.status_code == 200
        data = cloud_resp.json()
        assert data["profile"] == "cloud"
        assert data["stt"] == {"name": "deepgram", "mode": "cloud", "status": "unavailable"}
        assert data["vision"] == {
            "name": "gemini-vision",
            "mode": "cloud",
            "status": "unavailable",
        }
        assert data["llm"] == {"name": "gemini", "mode": "cloud", "status": "unavailable"}

        back_to_mock = client.patch("/api/v1/providers", json={"profile": "mock"})
        assert back_to_mock.status_code == 200
        assert back_to_mock.json()["profile"] == "mock"
        assert back_to_mock.json()["llm"]["status"] == "ready"
    finally:
        get_settings.cache_clear()


def test_deepgram_stt_provider_parses_transcript() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Token dg-test-key"
        assert request.headers["Content-Type"] == "audio/webm"
        return httpx.Response(
            200,
            json={
                "results": {
                    "channels": [
                        {"alternatives": [{"transcript": "Itchy forearm."}]}
                    ]
                }
            },
        )

    provider = DeepgramSTTProvider(
        api_key="dg-test-key",
        transport=httpx.MockTransport(handler),
    )
    assert provider.is_ready() is True
    webm_bytes = b"\x1a\x45\xdf\xa3" + b"webm-audio-data"
    res = provider.transcribe_chunk(webm_bytes, sequence=0, sample_rate=16000, encoding="pcm_s16le")
    assert res.final_text == "Itchy forearm."
    assert res.confidence is None


def test_gemini_vision_and_ocr_providers_return_neutral_outputs() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-goog-api-key"] == "g-test-key"
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": "Visible pink patch on forearm."}]}}
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    vision = GeminiVisionProvider(api_key="g-test-key", transport=transport)
    vis_res = vision.describe_image(b"img", "image/jpeg", "webcam_capture")
    assert vis_res.description == "Visible pink patch on forearm."
    assert "not a diagnosis" in vis_res.limitations.lower()

    ocr = GeminiOCRProvider(api_key="g-test-key", transport=transport)
    ocr_res = ocr.extract_text(b"img", "image/png")
    assert ocr_res.text == "Visible pink patch on forearm."
    assert ocr_res.confidence is None


def test_gemini_llm_repairs_json_once_and_raises_on_persistent_failure() -> None:
    snapshot = _sample_snapshot()
    ev_id = str(snapshot.active_evidence_ids[0])
    calls = 0

    def repair_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "{bad json"}]}}]},
            )
        valid = json.dumps(
            {"text": "Ask about new soaps or lotions.", "evidence_ids": [ev_id]}
        )
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": valid}]}}]},
        )

    llm = GeminiLanguageModelProvider(
        api_key="g-test-key",
        transport=httpx.MockTransport(repair_handler),
    )
    draft = llm.generate_follow_up_question(snapshot)
    assert draft is not None
    assert calls == 2
    assert draft.text == "Ask about new soaps or lotions."

    def always_bad(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "not json"}]}}]},
        )

    bad_llm = GeminiLanguageModelProvider(
        api_key="g-test-key",
        transport=httpx.MockTransport(always_bad),
    )
    with pytest.raises(InvalidModelOutputError):
        bad_llm.generate_follow_up_question(snapshot)


def test_ollama_vision_and_llm_adapters_with_mock_transport() -> None:
    snapshot = _sample_snapshot()
    ev_id = str(snapshot.active_evidence_ids[0])

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": []})
        if request.url.path == "/api/generate":
            return httpx.Response(200, json={"response": "Visible dry skin area."})
        return httpx.Response(
            200,
            json={
                "message": {
                    "content": json.dumps(
                        {"text": "Ask about duration.", "evidence_ids": [ev_id]}
                    )
                }
            },
        )

    transport = httpx.MockTransport(handler)
    vis = OllamaVisionProvider(transport=transport)
    assert vis.is_ready() is True
    assert vis.describe_image(b"img", "image/jpeg", "webcam_capture").description == "Visible dry skin area."

    llm = OllamaLanguageModelProvider(transport=transport)
    assert llm.is_ready() is True
    draft = llm.generate_follow_up_question(snapshot)
    assert draft is not None
    assert draft.text == "Ask about duration."


def test_elevenlabs_stt_and_fallback_from_deepgram_failure() -> None:
    def failing_dg(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": "deepgram down"})

    def ok_elevenlabs(request: httpx.Request) -> httpx.Response:
        assert request.headers["xi-api-key"] == "el-test-key"
        return httpx.Response(200, json={"text": "Fallback transcript from ElevenLabs."})

    dg = DeepgramSTTProvider(
        api_key="dg-key",
        transport=httpx.MockTransport(failing_dg),
    )
    el = ElevenLabsSTTProvider(
        api_key="el-test-key",
        transport=httpx.MockTransport(ok_elevenlabs),
    )

    chain = FallbackSTTProvider([dg, el])
    assert chain.is_ready() is True
    res = chain.transcribe_chunk(
        b"\x1a\x45\xdf\xa3audio", sequence=0, sample_rate=16000, encoding="audio/webm"
    )
    assert res.provider == "elevenlabs"
    assert res.final_text == "Fallback transcript from ElevenLabs."


def test_groq_llm_and_fallback_from_gemini_failure() -> None:
    snapshot = _sample_snapshot()
    ev_id = str(snapshot.active_evidence_ids[0])

    def failing_gemini(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(504, json={"error": "gemini timeout"})

    def ok_groq(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer groq-test-key"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "text": "Ask about fever onset.",
                                    "evidence_ids": [ev_id],
                                }
                            )
                        }
                    }
                ]
            },
        )

    gemini = GeminiLanguageModelProvider(
        api_key="g-key",
        transport=httpx.MockTransport(failing_gemini),
    )
    groq = GroqLanguageModelProvider(
        api_key="groq-test-key",
        transport=httpx.MockTransport(ok_groq),
    )

    chain = FallbackLLMProvider([gemini, groq])
    draft = chain.generate_follow_up_question(snapshot)
    assert draft is not None
    assert draft.provider == "groq"
    assert draft.text == "Ask about fever onset."


def test_registry_builds_configured_fallback_chains() -> None:
    settings = Settings(
        _env_file=None,
        model_profile="cloud",
        stt_provider="deepgram",
        stt_fallback_providers="elevenlabs,mock",
        llm_provider="gemini",
        llm_fallback_providers="groq,mock",
    )
    registry = ProviderRegistry(settings)
    assert isinstance(registry.stt, FallbackSTTProvider)
    assert isinstance(registry.llm, FallbackLLMProvider)
    # Mock at end of chain makes the chain ready even without API keys.
    assert registry.stt.is_ready() is True
    assert registry.llm.is_ready() is True
