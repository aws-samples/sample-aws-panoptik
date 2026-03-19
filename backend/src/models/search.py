"""Pydantic models for natural language search."""

from pydantic import BaseModel, Field


class StructuredFilter(BaseModel):
    """Parsed filter from NL query."""

    services: list[str] = Field(default_factory=list)
    regions: list[str] = Field(default_factory=list)
    tags: dict[str, str] = Field(default_factory=dict)
    health: list[str] = Field(default_factory=list)
    attributes: dict[str, str] = Field(default_factory=dict)
    cost_threshold: float | None = None
    name_pattern: str = ""


class SearchRequest(BaseModel):
    """NL search request."""

    query: str = Field(min_length=1, max_length=500)


class SearchResult(BaseModel):
    """Search result with matched resources and applied filter."""

    resources: list[dict[str, object]] = Field(default_factory=list)
    filter_applied: StructuredFilter
    query: str
    total: int = 0
