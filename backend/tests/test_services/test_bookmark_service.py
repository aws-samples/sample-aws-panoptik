"""Tests for bookmark service."""

from unittest.mock import MagicMock, patch

import pytest

from src.services import bookmark_service


@pytest.fixture
def mock_dynamodb_table() -> MagicMock:
    """Mock DynamoDB table for bookmarks."""
    table = MagicMock()
    table.query.return_value = {
        "Items": [
            {
                "userId": "user-1",
                "viewId": "bk-001",
                "name": "My View",
                "viewState": '{"viewMode": "map", "selectedRegion": "us-east-1"}',
                "createdAt": "2024-01-01T00:00:00+00:00",
            }
        ]
    }
    return table


@pytest.mark.asyncio
async def test_list_bookmarks(mock_dynamodb_table: MagicMock) -> None:
    """Test listing bookmarks for a user."""
    with patch.object(bookmark_service, "_get_dynamodb_table", return_value=mock_dynamodb_table):
        results = await bookmark_service.list_bookmarks("user-1")

    assert len(results) == 1
    assert results[0].name == "My View"
    assert results[0].view_state["viewMode"] == "map"


@pytest.mark.asyncio
async def test_create_bookmark() -> None:
    """Test creating a bookmark."""
    mock_table = MagicMock()
    mock_table.put_item.return_value = {}

    with patch.object(bookmark_service, "_get_dynamodb_table", return_value=mock_table):
        result = await bookmark_service.create_bookmark(
            user_id="user-1",
            name="Test View",
            view_state={"viewMode": "graph"},
        )

    assert result.name == "Test View"
    assert result.bookmark_id  # UUID was generated
    mock_table.put_item.assert_called_once()


@pytest.mark.asyncio
async def test_delete_bookmark() -> None:
    """Test deleting a bookmark."""
    mock_table = MagicMock()
    mock_table.delete_item.return_value = {}

    with patch.object(bookmark_service, "_get_dynamodb_table", return_value=mock_table):
        result = await bookmark_service.delete_bookmark("bk-001", "user-1")

    assert result is True
    mock_table.delete_item.assert_called_once()


@pytest.mark.asyncio
async def test_delete_bookmark_failure() -> None:
    """Test deleting a non-existent bookmark."""
    mock_table = MagicMock()
    mock_table.delete_item.side_effect = Exception("ConditionalCheckFailed")

    with patch.object(bookmark_service, "_get_dynamodb_table", return_value=mock_table):
        result = await bookmark_service.delete_bookmark("nonexistent", "user-1")

    assert result is False
