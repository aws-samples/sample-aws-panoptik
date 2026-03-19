"""Tests for annotation service."""

from unittest.mock import MagicMock, patch

import pytest

from src.services import annotation_service


@pytest.fixture
def mock_dynamodb_table() -> MagicMock:
    """Mock DynamoDB table."""
    table = MagicMock()
    table.query.return_value = {
        "Items": [
            {
                "resourceArn": "arn:aws:ec2:us-east-1:123:instance/i-001",
                "sortKey": "user-1#2024-01-01T00:00:00+00:00",
                "annotationId": "ann-001",
                "text": "Test annotation",
                "userId": "user-1",
                "userName": "testuser",
                "createdAt": "2024-01-01T00:00:00+00:00",
                "updatedAt": "2024-01-01T00:00:00+00:00",
            }
        ]
    }
    return table


@pytest.mark.asyncio
async def test_list_annotations(mock_dynamodb_table: MagicMock) -> None:
    """Test listing annotations for a resource."""
    with patch.object(annotation_service, "_get_dynamodb_table", return_value=mock_dynamodb_table):
        results = await annotation_service.list_annotations(
            "arn:aws:ec2:us-east-1:123:instance/i-001"
        )

    assert len(results) == 1
    assert results[0].annotation_id == "ann-001"
    assert results[0].text == "Test annotation"


@pytest.mark.asyncio
async def test_create_annotation() -> None:
    """Test creating an annotation."""
    mock_table = MagicMock()
    mock_table.put_item.return_value = {}

    with patch.object(annotation_service, "_get_dynamodb_table", return_value=mock_table):
        result = await annotation_service.create_annotation(
            resource_arn="arn:test",
            text="New annotation",
            user_id="user-1",
            user_name="testuser",
        )

    assert result.text == "New annotation"
    assert result.user_id == "user-1"
    assert result.annotation_id  # UUID was generated
    mock_table.put_item.assert_called_once()


@pytest.mark.asyncio
async def test_update_annotation_owner_only() -> None:
    """Test that only annotation owner can update."""
    mock_table = MagicMock()
    mock_table.scan.return_value = {
        "Items": [
            {
                "resourceArn": "arn:test",
                "sortKey": "user-1#ts",
                "annotationId": "ann-001",
                "text": "Old text",
                "userId": "user-1",
                "userName": "testuser",
                "createdAt": "2024-01-01T00:00:00+00:00",
                "updatedAt": "2024-01-01T00:00:00+00:00",
            }
        ]
    }

    with patch.object(annotation_service, "_get_dynamodb_table", return_value=mock_table):
        # Owner can update
        result = await annotation_service.update_annotation("ann-001", "Updated", "user-1")
        assert result is not None
        assert result.text == "Updated"

        # Non-owner cannot update
        result = await annotation_service.update_annotation("ann-001", "Updated", "user-2")
        assert result is None


@pytest.mark.asyncio
async def test_delete_annotation_owner_only() -> None:
    """Test that only annotation owner can delete."""
    mock_table = MagicMock()
    mock_table.scan.return_value = {
        "Items": [
            {
                "resourceArn": "arn:test",
                "sortKey": "user-1#ts",
                "annotationId": "ann-001",
                "userId": "user-1",
            }
        ]
    }

    with patch.object(annotation_service, "_get_dynamodb_table", return_value=mock_table):
        # Owner can delete
        result = await annotation_service.delete_annotation("ann-001", "user-1")
        assert result is True

        # Non-owner cannot delete
        result = await annotation_service.delete_annotation("ann-001", "user-2")
        assert result is False


@pytest.mark.asyncio
async def test_delete_annotation_not_found() -> None:
    """Test deleting non-existent annotation."""
    mock_table = MagicMock()
    mock_table.scan.return_value = {"Items": []}

    with patch.object(annotation_service, "_get_dynamodb_table", return_value=mock_table):
        result = await annotation_service.delete_annotation("nonexistent", "user-1")
        assert result is False
