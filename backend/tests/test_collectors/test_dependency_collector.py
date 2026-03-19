"""Tests for dependency collector."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.collectors.dependency_collector import DependencyCollector


@pytest.mark.asyncio
async def test_dependency_collector_no_accounts() -> None:
    """Test dependency collector exits gracefully with no accounts."""
    collector = DependencyCollector()
    with patch.object(collector, "get_accounts", return_value=[]):
        await collector.run()


@pytest.mark.asyncio
async def test_dependency_collector_extracts_relationships() -> None:
    """Test relationship extraction from Config items."""
    collector = DependencyCollector()

    config_item = {
        "resourceId": "i-0abc123",
        "resourceType": "AWS::EC2::Instance",
        "relationships": [
            {
                "resourceId": "sg-001",
                "resourceType": "AWS::EC2::SecurityGroup",
                "relationshipName": "Is associated with SecurityGroup",
            },
            {
                "resourceId": "subnet-001",
                "resourceType": "AWS::EC2::Subnet",
                "relationshipName": "Is contained in Subnet",
            },
        ],
    }

    rels = collector._extract_relationships(config_item)
    assert len(rels) == 2
    assert rels[0]["resource_id"] == "sg-001"
    assert rels[0]["relationship_type"] == "Is associated with SecurityGroup"
    assert rels[1]["resource_id"] == "subnet-001"


@pytest.mark.asyncio
async def test_dependency_collector_collects_region() -> None:
    """Test dependency collection for a region."""
    collector = DependencyCollector()

    mock_config_client = MagicMock()
    mock_config_client.batch_get_resource_config.return_value = {
        "baseConfigurationItems": [
            {
                "resourceId": "i-0abc123",
                "resourceType": "AWS::EC2::Instance",
                "relationships": [
                    {
                        "resourceId": "sg-001",
                        "resourceType": "AWS::EC2::SecurityGroup",
                        "relationshipName": "Is associated with SecurityGroup",
                    },
                ],
            },
        ],
    }

    with (
        patch.object(
            collector,
            "get_accounts",
            return_value=[
                {"account_id": "123", "role_arn": "arn:role", "external_id": "ext"},
            ],
        ),
        patch.object(collector, "get_regions", return_value=["us-east-1"]),
        patch.object(
            collector,
            "get_client_for_region",
            new_callable=AsyncMock,
            return_value=mock_config_client,
        ),
        patch(
            "src.collectors.dependency_collector.cache_get_json",
            new_callable=AsyncMock,
            return_value=[
                {
                    "resource_id": "i-0abc123",
                    "resource_type": "AWS::EC2::Instance",
                    "name": "test-instance",
                    "service": "EC2",
                    "status": "active",
                },
            ],
        ),
        patch(
            "src.collectors.dependency_collector.cache_set_json",
            new_callable=AsyncMock,
            return_value=True,
        ) as mock_cache,
    ):
        await collector.run()
        assert mock_cache.call_count >= 1
