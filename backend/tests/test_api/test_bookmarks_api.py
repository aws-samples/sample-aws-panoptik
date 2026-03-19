"""Tests for bookmarks API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from src.models.bookmark import Bookmark


@pytest.mark.asyncio
async def test_list_bookmarks(client: AsyncClient) -> None:
    """Test GET /api/bookmarks."""
    mock_bookmarks = [
        Bookmark(
            bookmark_id="bk-001",
            user_id="dev-user",
            name="My View",
            view_state={"viewMode": "map"},
            created_at="2024-01-01T00:00:00Z",
        )
    ]
    with patch(
        "src.api.bookmarks.bookmark_service.list_bookmarks",
        new_callable=AsyncMock,
        return_value=mock_bookmarks,
    ):
        response = await client.get("/api/bookmarks")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "My View"


@pytest.mark.asyncio
async def test_create_bookmark(client: AsyncClient) -> None:
    """Test POST /api/bookmarks."""
    mock_bookmark = Bookmark(
        bookmark_id="bk-002",
        user_id="dev-user",
        name="Test View",
        view_state={"viewMode": "graph"},
        created_at="2024-01-01T00:00:00Z",
    )
    with patch(
        "src.api.bookmarks.bookmark_service.create_bookmark",
        new_callable=AsyncMock,
        return_value=mock_bookmark,
    ):
        response = await client.post(
            "/api/bookmarks",
            json={"name": "Test View", "view_state": {"viewMode": "graph"}},
        )

    assert response.status_code == 201
    assert response.json()["name"] == "Test View"


@pytest.mark.asyncio
async def test_delete_bookmark(client: AsyncClient) -> None:
    """Test DELETE /api/bookmarks/{id}."""
    with patch(
        "src.api.bookmarks.bookmark_service.delete_bookmark",
        new_callable=AsyncMock,
        return_value=True,
    ):
        response = await client.delete("/api/bookmarks/bk-001")

    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_bookmark_not_found(client: AsyncClient) -> None:
    """Test DELETE /api/bookmarks/{id} returns 404."""
    with patch(
        "src.api.bookmarks.bookmark_service.delete_bookmark",
        new_callable=AsyncMock,
        return_value=False,
    ):
        response = await client.delete("/api/bookmarks/nonexistent")

    assert response.status_code == 404
