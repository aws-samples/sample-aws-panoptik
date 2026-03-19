"""Pydantic models for dependency graph."""

from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    """A node in the dependency graph."""

    id: str
    resource_type: str
    name: str
    region: str = ""
    health_status: str = "unknown"
    service: str = ""
    criticality_score: int = 0
    severity_level: str = "low"


class GraphEdge(BaseModel):
    """An edge in the dependency graph."""

    source: str
    target: str
    relationship_type: str


class DependencyGraph(BaseModel):
    """Full dependency graph for a resource."""

    root_id: str
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
