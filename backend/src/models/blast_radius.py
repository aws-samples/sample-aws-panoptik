"""Pydantic models for blast radius analysis."""

from pydantic import BaseModel, Field

from src.models.graph import GraphEdge, GraphNode


class ImpactSummary(BaseModel):
    """Summary of blast radius impact."""

    total_affected: int = 0
    services_affected: list[str] = Field(default_factory=list)
    severity_score: str = "low"  # low, medium, high, critical
    by_criticality: dict[str, int] = Field(
        default_factory=lambda: {"critical": 0, "high": 0, "medium": 0, "low": 0}
    )


class BlastRadiusResult(BaseModel):
    """Full blast radius analysis result."""

    root_id: str
    affected_resources: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    impact_summary: ImpactSummary = Field(default_factory=ImpactSummary)
