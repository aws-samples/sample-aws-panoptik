"""Pydantic models for FinOps recommendations."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class RecommendationType(str, Enum):
    """Type of FinOps recommendation."""

    RIGHT_SIZING = "right-sizing"
    IDLE = "idle"
    RI_SP = "ri-sp"


class RiskLevel(str, Enum):
    """Risk level for a recommendation."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Recommendation(BaseModel):
    """A single FinOps recommendation."""

    id: str
    type: RecommendationType
    resource_id: str
    resource_arn: str = ""
    resource_type: str = ""
    region: str = ""
    current_cost: float = 0.0
    estimated_savings: float = 0.0
    risk_level: RiskLevel = RiskLevel.LOW
    recommended_action: str = ""
    current_config: dict[str, object] = Field(default_factory=dict)
    recommended_config: dict[str, object] = Field(default_factory=dict)
    source: str = ""
    account_id: str = ""
    dismissed: bool = False
    created_at: str = ""


class RecommendationList(BaseModel):
    """Paginated list of recommendations."""

    recommendations: list[Recommendation] = Field(default_factory=list)
    total: int = 0
    filtered_total: int = 0


class SavingsByType(BaseModel):
    """Savings breakdown for one recommendation type."""

    type: RecommendationType
    count: int = 0
    savings: float = 0.0


class FinOpsSummary(BaseModel):
    """Aggregated FinOps savings summary."""

    total_potential_savings: float = 0.0
    realized_savings: float = 0.0
    recommendation_count: int = 0
    by_type: list[SavingsByType] = Field(default_factory=list)
    currency: str = "USD"
    as_of: str = ""


class DismissResponse(BaseModel):
    """Response after dismissing a recommendation."""

    id: str
    dismissed: bool = True
