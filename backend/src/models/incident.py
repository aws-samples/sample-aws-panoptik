"""Pydantic models for the Incident Commander feature."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class IncidentSeverity(str, Enum):
    """Incident severity levels."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class IncidentStatus(str, Enum):
    """Incident lifecycle status."""

    DETECTED = "DETECTED"
    INVESTIGATING = "INVESTIGATING"
    MITIGATED = "MITIGATED"
    RESOLVED = "RESOLVED"

    @staticmethod
    def valid_transitions() -> dict[str, list[str]]:
        """Return allowed status transitions as a pure function (D5)."""
        return {
            "DETECTED": ["INVESTIGATING"],
            "INVESTIGATING": ["MITIGATED"],
            "MITIGATED": ["RESOLVED"],
            "RESOLVED": [],
        }

    def can_transition_to(self, target: IncidentStatus) -> bool:
        """Check if transition to target status is allowed."""
        allowed = self.valid_transitions().get(self.value, [])
        return target.value in allowed


class IncidentEvent(BaseModel):
    """A single event in the incident timeline."""

    id: str
    timestamp: datetime
    event_type: str  # alarm, metric, security, config_change, status_change
    source: str
    description: str
    resource_id: str = ""
    raw_data: dict[str, object] = Field(default_factory=dict)


class HypothesisConfidence(str, Enum):
    """Confidence level for AI-generated hypotheses."""

    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class IncidentHypothesis(BaseModel):
    """AI-generated root cause hypothesis."""

    id: str
    title: str
    confidence: HypothesisConfidence
    explanation: str
    evidence: list[str] = Field(default_factory=list)
    investigation_steps: list[str] = Field(default_factory=list)


class Incident(BaseModel):
    """Full incident record stored in Redis."""

    id: str
    title: str
    severity: IncidentSeverity
    status: IncidentStatus = IncidentStatus.DETECTED
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None
    affected_resources: list[str] = Field(default_factory=list)
    timeline: list[IncidentEvent] = Field(default_factory=list)
    hypotheses: list[IncidentHypothesis] = Field(default_factory=list)
    hypotheses_generated_at: datetime | None = None  # D3: cache staleness check
    account_id: str = ""
    regions: list[str] = Field(default_factory=list)
    correlated_alarm_arns: list[str] = Field(default_factory=list)


class IncidentListResponse(BaseModel):
    """Response for listing incidents."""

    incidents: list[Incident]
    total: int


class StatusUpdateRequest(BaseModel):
    """Request body for status transition."""

    status: IncidentStatus
