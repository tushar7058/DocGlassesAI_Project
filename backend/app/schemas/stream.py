"""WebSocket event schemas for /api/v1/encounters/{encounter_id}/stream."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class AudioStartEvent(BaseModel):
    type: Literal["audio.start"]
    sample_rate: int = Field(default=16000, ge=8000, le=48000)
    encoding: str = Field(default="pcm_s16le", min_length=1, max_length=32)
    channels: int = Field(default=1, ge=1, le=2)


class AudioChunkEvent(BaseModel):
    type: Literal["audio.chunk"]
    sequence: int = Field(ge=0)
    timestamp: str | None = None
    encoding: str = Field(default="pcm_s16le", min_length=1, max_length=32)
    data: str = Field(min_length=1)


class AudioStopEvent(BaseModel):
    type: Literal["audio.stop"]


class PingEvent(BaseModel):
    type: Literal["ping"]


class TranscriptPartialEvent(BaseModel):
    type: Literal["transcript.partial"] = "transcript.partial"
    segment_id: UUID
    sequence: int
    text: str
    is_final: Literal[False] = False
    start_ms: int
    end_ms: int


class TranscriptFinalEvent(BaseModel):
    type: Literal["transcript.final"] = "transcript.final"
    segment_id: UUID
    sequence: int
    text: str
    is_final: Literal[True] = True
    start_ms: int
    end_ms: int
    evidence_id: UUID


class StreamErrorEvent(BaseModel):
    type: Literal["error"] = "error"
    code: str
    message: str
    retryable: bool = False


class PongEvent(BaseModel):
    type: Literal["pong"] = "pong"
