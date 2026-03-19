"""Tests for search service."""

import json
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.models.search import StructuredFilter
from src.services.search_service import (
    _keyword_fallback,
    _matches_filter,
    execute_search,
    parse_query,
    search,
)


def test_keyword_fallback() -> None:
    """Test keyword fallback produces name_pattern."""
    result = _keyword_fallback("unencrypted S3 buckets")
    assert result.name_pattern == "unencrypted S3 buckets"
    assert result.services == []


def test_matches_filter_service() -> None:
    """Test service filter matching."""
    resource = {"service": "EC2", "resource_type": "AWS::EC2::Instance", "name": "web"}
    f = StructuredFilter(services=["EC2"])
    assert _matches_filter(resource, f) is True

    f2 = StructuredFilter(services=["S3"])
    assert _matches_filter(resource, f2) is False


def test_matches_filter_region() -> None:
    """Test region filter matching."""
    resource = {"region": "us-east-1", "name": "test"}
    f = StructuredFilter(regions=["us-east-1"])
    assert _matches_filter(resource, f) is True

    f2 = StructuredFilter(regions=["eu-west-1"])
    assert _matches_filter(resource, f2) is False


def test_matches_filter_tags() -> None:
    """Test tag filter matching."""
    resource = {"tags": {"Environment": "prod"}, "name": "test"}
    f = StructuredFilter(tags={"Environment": "prod"})
    assert _matches_filter(resource, f) is True

    f2 = StructuredFilter(tags={"Environment": "dev"})
    assert _matches_filter(resource, f2) is False


def test_matches_filter_name_pattern() -> None:
    """Test name pattern matching."""
    resource = {"name": "my-web-server", "resource_id": "i-001", "arn": ""}
    f = StructuredFilter(name_pattern="web")
    assert _matches_filter(resource, f) is True

    f2 = StructuredFilter(name_pattern="database")
    assert _matches_filter(resource, f2) is False


def test_matches_filter_health() -> None:
    """Test health filter matching."""
    resource = {"status": "healthy", "name": "test"}
    f = StructuredFilter(health=["healthy"])
    assert _matches_filter(resource, f) is True

    f2 = StructuredFilter(health=["critical"])
    assert _matches_filter(resource, f2) is False


def test_matches_filter_empty() -> None:
    """Test that empty filter matches everything."""
    resource = {"name": "test", "service": "EC2"}
    f = StructuredFilter()
    assert _matches_filter(resource, f) is True


@pytest.mark.asyncio
async def test_parse_query_bedrock_success() -> None:
    """Test parse_query with successful Amazon Bedrock response."""
    bedrock_response = {
        "content": [{"text": '{"services": ["EC2"], "regions": ["us-east-1"]}'}]
    }
    mock_body = MagicMock()
    mock_body.read.return_value = json.dumps(bedrock_response).encode()

    mock_client = MagicMock()
    mock_client.invoke_model.return_value = {"body": mock_body}

    with patch("src.services.search_service._get_bedrock_client", return_value=mock_client):
        result = await parse_query("show me EC2 instances in us-east-1")

    assert "EC2" in result.services
    assert "us-east-1" in result.regions


@pytest.mark.asyncio
async def test_parse_query_bedrock_failure_falls_back() -> None:
    """Test parse_query falls back on Amazon Bedrock failure."""
    mock_client = MagicMock()
    mock_client.invoke_model.side_effect = Exception("Amazon Bedrock unavailable")

    with patch("src.services.search_service._get_bedrock_client", return_value=mock_client):
        result = await parse_query("show me EC2 instances")

    assert result.name_pattern == "show me EC2 instances"


@pytest.mark.asyncio
async def test_execute_search_with_cached_resources() -> None:
    """Test search execution against cached resources."""
    resources = [
        {"name": "web-server", "service": "EC2", "resource_type": "AWS::EC2::Instance",
         "region": "us-east-1", "status": "healthy", "tags": {}, "resource_id": "i-001"},
        {"name": "my-bucket", "service": "S3", "resource_type": "AWS::S3::Bucket",
         "region": "us-east-1", "status": "healthy", "tags": {}, "resource_id": "bucket-1"},
    ]

    with patch(
        "src.services.search_service.cache_get_json",
        new_callable=AsyncMock,
        return_value=resources,
    ):
        results = await execute_search(StructuredFilter(services=["EC2"]))

    assert len(results) == 1
    assert results[0]["name"] == "web-server"


@pytest.mark.asyncio
async def test_execute_search_no_cache() -> None:
    """Test search returns empty when cache is empty."""
    with patch(
        "src.services.search_service.cache_get_json",
        new_callable=AsyncMock,
        return_value=None,
    ):
        results = await execute_search(StructuredFilter(services=["EC2"]))

    assert results == []


@pytest.mark.asyncio
async def test_search_full_flow() -> None:
    """Test full search flow with Amazon Bedrock fallback on error."""
    resources = [
        {"name": "test-server", "service": "EC2", "resource_type": "AWS::EC2::Instance",
         "region": "us-east-1", "status": "healthy", "tags": {}, "resource_id": "i-001",
         "arn": ""},
    ]

    mock_client = MagicMock()
    mock_client.invoke_model.side_effect = Exception("Amazon Bedrock unavailable")

    with (
        patch("src.services.search_service._get_bedrock_client", return_value=mock_client),
        patch(
            "src.services.search_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=resources,
        ),
    ):
        result = await search("test-server")

    assert result.total == 1
    assert result.query == "test-server"
