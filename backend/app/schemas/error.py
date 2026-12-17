"""Structured error response schemas."""

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Machine-readable error code and human-readable message."""

    code: str
    message: str


class ErrorResponse(BaseModel):
    """Standard API error envelope."""

    error: ErrorDetail
