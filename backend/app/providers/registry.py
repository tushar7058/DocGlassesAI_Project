"""Thread-safe provider registry supporting mock, local, and cloud switching."""

from threading import Lock
from typing import Literal

from app.core.config import ModelProfile, Settings
from app.providers.fallback import (
    FallbackLLMProvider,
    FallbackOCRProvider,
    FallbackSTTProvider,
    FallbackVisionProvider,
)
from app.providers.llm.base import LanguageModelProvider
from app.providers.llm.gemini import GeminiLanguageModelProvider
from app.providers.llm.groq import GroqLanguageModelProvider
from app.providers.llm.mock import MockLanguageModelProvider
from app.providers.llm.ollama import OllamaLanguageModelProvider
from app.providers.ocr.base import OCRProvider
from app.providers.ocr.gemini import GeminiOCRProvider
from app.providers.ocr.mock import MockOCRProvider
from app.providers.ocr.tesseract import TesseractOCRProvider
from app.providers.stt.base import SpeechToTextProvider
from app.providers.stt.deepgram import DeepgramSTTProvider
from app.providers.stt.elevenlabs import ElevenLabsSTTProvider
from app.providers.stt.faster_whisper import FasterWhisperProvider
from app.providers.stt.mock import MockSpeechToTextProvider
from app.providers.vision.base import VisionProvider
from app.providers.vision.gemini import GeminiVisionProvider
from app.providers.vision.mock import MockVisionProvider
from app.providers.vision.ollama import OllamaVisionProvider

ProviderMode = Literal["mock", "local", "cloud"]

_PROFILE_DEFAULTS: dict[ModelProfile, dict[str, str]] = {
    "mock": {"stt": "mock", "vision": "mock", "ocr": "mock", "llm": "mock"},
    "local": {
        "stt": "faster_whisper",
        "vision": "ollama",
        "ocr": "tesseract",
        "llm": "ollama",
    },
    "cloud": {
        "stt": "deepgram",
        "vision": "gemini",
        "ocr": "gemini",
        "llm": "gemini",
    },
}


def _mode_for_name(name: str) -> ProviderMode:
    if name in {"deepgram", "elevenlabs", "gemini", "groq"}:
        return "cloud"
    if name in {"faster_whisper", "ollama", "tesseract"}:
        return "local"
    return "mock"


def _parse_chain(primary: str, fallbacks_csv: str) -> list[str]:
    names = [primary]
    for item in fallbacks_csv.split(","):
        cleaned = item.strip().lower()
        if cleaned and cleaned not in names:
            names.append(cleaned)
    return names


class ProviderRegistry:
    """Manages active STT, Vision, OCR, and LLM provider instances."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._lock = Lock()
        defaults = _PROFILE_DEFAULTS[settings.model_profile]
        self._selection: dict[str, str] = {
            "stt": (settings.stt_provider or defaults["stt"]).strip().lower(),
            "vision": (settings.vision_provider or defaults["vision"]).strip().lower(),
            "ocr": (settings.ocr_provider or defaults["ocr"]).strip().lower(),
            "llm": (settings.llm_provider or defaults["llm"]).strip().lower(),
        }
        self._stt: SpeechToTextProvider = self._build_stt_chain()
        self._vision: VisionProvider = self._build_vision_chain()
        self._ocr: OCRProvider = self._build_ocr_chain()
        self._llm: LanguageModelProvider = self._build_llm_chain()

    def _build_stt_chain(self) -> SpeechToTextProvider:
        names = _parse_chain(
            self._selection["stt"], self._settings.stt_fallback_providers
        )
        if len(names) == 1:
            return self._build_stt(names[0])
        return FallbackSTTProvider([self._build_stt(n) for n in names])

    def _build_vision_chain(self) -> VisionProvider:
        names = _parse_chain(
            self._selection["vision"], self._settings.vision_fallback_providers
        )
        if len(names) == 1:
            return self._build_vision(names[0])
        return FallbackVisionProvider([self._build_vision(n) for n in names])

    def _build_ocr_chain(self) -> OCRProvider:
        names = _parse_chain(
            self._selection["ocr"], self._settings.ocr_fallback_providers
        )
        if len(names) == 1:
            return self._build_ocr(names[0])
        return FallbackOCRProvider([self._build_ocr(n) for n in names])

    def _build_llm_chain(self) -> LanguageModelProvider:
        names = _parse_chain(
            self._selection["llm"], self._settings.llm_fallback_providers
        )
        if len(names) == 1:
            return self._build_llm(names[0])
        return FallbackLLMProvider([self._build_llm(n) for n in names])

    def _build_stt(self, name: str) -> SpeechToTextProvider:
        if name == "deepgram":
            return DeepgramSTTProvider(
                api_key=self._settings.deepgram_api_key,
                model=self._settings.deepgram_model,
                base_url=self._settings.deepgram_base_url,
                timeout_seconds=self._settings.stt_timeout_seconds,
            )
        if name == "elevenlabs":
            return ElevenLabsSTTProvider(
                api_key=self._settings.elevenlabs_api_key,
                model=self._settings.elevenlabs_stt_model,
                base_url=self._settings.elevenlabs_base_url,
                timeout_seconds=self._settings.stt_timeout_seconds,
            )
        if name == "faster_whisper":
            return FasterWhisperProvider(model_size=self._settings.faster_whisper_model)
        return MockSpeechToTextProvider()

    def _build_vision(self, name: str) -> VisionProvider:
        if name == "gemini":
            return GeminiVisionProvider(
                api_key=self._settings.google_api_key,
                model=self._settings.gemini_model,
                base_url=self._settings.gemini_base_url,
                timeout_seconds=self._settings.vision_timeout_seconds,
            )
        if name == "ollama":
            return OllamaVisionProvider(
                base_url=self._settings.ollama_base_url,
                model=self._settings.ollama_vision_model,
                timeout_seconds=self._settings.vision_timeout_seconds,
            )
        return MockVisionProvider()

    def _build_ocr(self, name: str) -> OCRProvider:
        if name == "gemini":
            return GeminiOCRProvider(
                api_key=self._settings.google_api_key,
                model=self._settings.gemini_model,
                base_url=self._settings.gemini_base_url,
                timeout_seconds=self._settings.vision_timeout_seconds,
            )
        if name == "tesseract":
            return TesseractOCRProvider()
        return MockOCRProvider()

    def _build_llm(self, name: str) -> LanguageModelProvider:
        if name == "gemini":
            return GeminiLanguageModelProvider(
                api_key=self._settings.google_api_key,
                model=self._settings.gemini_model,
                base_url=self._settings.gemini_base_url,
                timeout_seconds=self._settings.llm_timeout_seconds,
            )
        if name == "groq":
            return GroqLanguageModelProvider(
                api_key=self._settings.groq_api_key,
                model=self._settings.groq_llm_model,
                base_url=self._settings.groq_base_url,
                timeout_seconds=self._settings.llm_timeout_seconds,
            )
        if name == "ollama":
            return OllamaLanguageModelProvider(
                base_url=self._settings.ollama_base_url,
                model=self._settings.ollama_llm_model,
                timeout_seconds=self._settings.llm_timeout_seconds,
            )
        return MockLanguageModelProvider()

    @property
    def stt(self) -> SpeechToTextProvider:
        with self._lock:
            return self._stt

    @property
    def vision(self) -> VisionProvider:
        with self._lock:
            return self._vision

    @property
    def ocr(self) -> OCRProvider:
        with self._lock:
            return self._ocr

    @property
    def llm(self) -> LanguageModelProvider:
        with self._lock:
            return self._llm

    def configure(
        self,
        profile: ModelProfile | None = None,
        stt: str | None = None,
        vision: str | None = None,
        ocr: str | None = None,
        llm: str | None = None,
    ) -> None:
        """Hot-swap active providers by profile and/or individual modality."""
        with self._lock:
            if profile is not None:
                self._selection = dict(_PROFILE_DEFAULTS[profile])
            if stt is not None:
                self._selection["stt"] = stt.strip().lower()
            if vision is not None:
                self._selection["vision"] = vision.strip().lower()
            if ocr is not None:
                self._selection["ocr"] = ocr.strip().lower()
            if llm is not None:
                self._selection["llm"] = llm.strip().lower()

            self._stt = self._build_stt_chain()
            self._vision = self._build_vision_chain()
            self._ocr = self._build_ocr_chain()
            self._llm = self._build_llm_chain()

    def status_snapshot(self) -> dict[str, object]:
        """Return non-secret readiness and mode metadata for all providers."""
        with self._lock:
            modes = {_mode_for_name(v) for v in self._selection.values()}
            overall = next(iter(modes)) if len(modes) == 1 else "mixed"
            return {
                "profile": overall,
                "sequential_inference": self._settings.sequential_inference,
                "stt": {
                    "name": self._stt.name,
                    "mode": _mode_for_name(self._selection["stt"]),
                    "status": "ready" if self._stt.is_ready() else "unavailable",
                },
                "vision": {
                    "name": self._vision.name,
                    "mode": _mode_for_name(self._selection["vision"]),
                    "status": "ready" if self._vision.is_ready() else "unavailable",
                },
                "ocr": {
                    "name": self._ocr.name,
                    "mode": _mode_for_name(self._selection["ocr"]),
                    "status": "ready" if self._ocr.is_ready() else "unavailable",
                },
                "llm": {
                    "name": self._llm.name,
                    "mode": _mode_for_name(self._selection["llm"]),
                    "status": "ready" if self._llm.is_ready() else "unavailable",
                },
            }
