"""Tests for search API endpoint."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from src.models.search import SearchResult, StructuredFilter


@pytest.mark.asyncio
async def test_search_endpoint(client: AsyncClient) -> None:
    """Test POST /api/search returns results."""
    mock_result = SearchResult(
        resources=[{"name": "test", "service": "EC2"}],
        filter_applied=StructuredFilter(name_pattern="test"),
        query="test",
        total=1,
    )
    with patch(
        "src.api.search.search",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        response = await client.post("/api/search", json={"query": "test"})

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["query"] == "test"


@pytest.mark.asyncio
async def test_search_endpoint_empty_query(client: AsyncClient) -> None:
    """Test POST /api/search rejects empty query."""
    response = await client.post("/api/search", json={"query": ""})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_search_endpoint_long_query(client: AsyncClient) -> None:
    """Test POST /api/search rejects query over 500 chars."""
    response = await client.post("/api/search", json={"query": "a" * 501})
    assert response.status_code == 422
