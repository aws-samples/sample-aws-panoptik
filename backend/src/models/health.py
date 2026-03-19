"""Health check response model."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response model for the health check endpoint."""

    status: Literal["healthy", "degraded"]
    redis: Literal["connected", "unavailable"]
    aws: Literal["connected", "unavailable"] = "unavailable"
