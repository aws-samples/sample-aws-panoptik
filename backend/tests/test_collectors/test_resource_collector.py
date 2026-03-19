"""Tests for resource collector: Config query mocking, result parsing."""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.collectors.resource_collector import ResourceCollector, _parse_resource


def test_parse_resource_basic() -> None:
    """Test parsing a basic AWS Config result."""
    raw = {
        "resourceId": "i-0abc123",
        "resourceType": "AWS::EC2::Instance",
        "resourceName": "my-instance",
        "awsRegion": "us-east-1",
        "accountId": "123456789012",
        "arn": "arn:aws:ec2:us-east-1:123456789012:instance/i-0abc123",
        "configuration": '{"instanceType": "t3.micro"}',
        "tags": [{"key": "Name", "value": "my-instance"}],
    }

    resource = _parse_resource(raw, "123456789012", "us-east-1")

    assert resource.resource_id == "i-0abc123"
    assert resource.resource_type == "AWS::EC2::Instance"
    assert resource.service == "EC2"
    assert resource.name == "my-instance"
    assert resource.tags == {"Name": "my-instance"}
    assert resource.configuration["instanceType"] == "t3.micro"


def test_parse_resource_empty_tags() -> None:
    """Test parsing resource with no tags."""
    raw = {
        "resourceId": "bucket-1",
        "resourceType": "AWS::S3::Bucket",
        "resourceName": "my-bucket",
        "awsRegion": "us-east-1",
        "accountId": "123456789012",
        "configuration": "{}",
        "tags": [],
    }

    resource = _parse_resource(raw, "123456789012", "us-east-1")
    assert resource.tags == {}
    assert resource.name == "my-bucket"


@pytest.mark.asyncio
async def test_collect_region(mock_boto3_config: MagicMock) -> None:
    """Test collecting resources from a region."""
    collector = ResourceCollector()
    resources = await collector.collect_region(
        mock_boto3_config, "us-east-1", "123456789012"
    )

    assert len(resources) == 1
    assert resources[0].resource_id == "i-0abc123"
    assert resources[0].service == "EC2"


@pytest.mark.asyncio
async def test_run_stores_in_cache(
    mock_boto3_config: MagicMock,
    sample_account_config: list[object],
) -> None:
    """Test that run() stores results in Redis cache."""
    collector = ResourceCollector()

    with (
        patch.object(
            collector, "get_accounts",
            return_value=[{
                "account_id": "123456789012",
                "role_arn": "arn:aws:iam::123456789012:role/Test",
                "external_id": "ext-id",
            }],
        ),
        patch.object(
            collector, "get_regions", return_value=["us-east-1"],
        ),
        patch.object(
            collector, "get_client_for_region",
            return_value=mock_boto3_config,
        ),
        patch("src.collectors.resource_collector.cache_set_json", new_callable=AsyncMock) as mock_cache,
    ):
        await collector.run()

    # Should have cached: resources per region, individual resource, region summaries
    assert mock_cache.call_count >= 2
