"""Tests for annotations API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from src.models.annotation import Annotation


@pytest.mark.asyncio
async def test_list_annotations(client: AsyncClient) -> None:
    """Test GET /api/resources/{id}/annotations."""
    mock_annotations = [
        Annotation(
            annotation_id="ann-001",
            resource_arn="res-001",
            user_id="user-1",
            user_name="testuser",
            text="Test note",
            created_at="2024-01-01T00:00:00Z",
        )
    ]
    with patch(
        "src.api.annotations.annotation_service.list_annotations",
        new_callable=AsyncMock,
        return_value=mock_annotations,
    ):
        response = await client.get("/api/resources/annotations?resource_id=res-001")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["text"] == "Test note"


@pytest.mark.asyncio
async def test_create_annotation(client: AsyncClient) -> None:
    """Test POST /api/resources/{id}/annotations."""
    mock_annotation = Annotation(
        annotation_id="ann-002",
        resource_arn="res-001",
        user_id="dev-user",
        user_name="dev-user",
        text="New note",
        created_at="2024-01-01T00:00:00Z",
    )
    with patch(
        "src.api.annotations.annotation_service.create_annotation",
        new_callable=AsyncMock,
        return_value=mock_annotation,
    ):
        response = await client.post(
            "/api/resources/annotations?resource_id=res-001",
            json={"text": "New note"},
        )

    assert response.status_code == 201
    assert response.json()["text"] == "New note"


@pytest.mark.asyncio
async def test_update_annotation_not_found(client: AsyncClient) -> None:
    """Test PUT /api/annotations/{id} returns 404 when not found."""
    with patch(
        "src.api.annotations.annotation_service.update_annotation",
        new_callable=AsyncMock,
        return_value=None,
    ):
        response = await client.put(
            "/api/annotations/nonexistent",
            json={"text": "Updated"},
        )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_annotation(client: AsyncClient) -> None:
    """Test DELETE /api/annotations/{id}."""
    with patch(
        "src.api.annotations.annotation_service.delete_annotation",
        new_callable=AsyncMock,
        return_value=True,
    ):
        response = await client.delete("/api/annotations/ann-001")

    assert response.status_code == 204
