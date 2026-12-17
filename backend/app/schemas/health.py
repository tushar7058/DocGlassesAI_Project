"""Health check response schema."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response payload for GET /health."""

    status: Literal["ok"]
    service: str
    version: str
