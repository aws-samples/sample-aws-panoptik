"""Tests for base collector: pagination, error handling, opt-in region failure."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.collectors.base_collector import BaseCollector


@pytest.fixture
def collector() -> BaseCollector:
    return BaseCollector()


@pytest.mark.asyncio
async def test_paginate_single_page(collector: BaseCollector) -> None:
    """Test pagination with a single page of results."""
    mock_client = MagicMock()
    mock_client.some_method.return_value = {
        "Items": [{"id": "1"}, {"id": "2"}],
    }

    results = await collector.paginate_sync_call(
        mock_client, "some_method", result_key="Items"
    )

    assert len(results) == 2
    assert results[0]["id"] == "1"


@pytest.mark.asyncio
async def test_paginate_multi_page(collector: BaseCollector) -> None:
    """Test pagination across multiple pages using NextToken."""
    mock_client = MagicMock()
    mock_client.some_method.side_effect = [
        {"Items": [{"id": "1"}], "NextToken": "token-1"},
        {"Items": [{"id": "2"}], "NextToken": "token-2"},
        {"Items": [{"id": "3"}]},
    ]

    results = await collector.paginate_sync_call(
        mock_client, "some_method", result_key="Items"
    )

    assert len(results) == 3
    assert mock_client.some_method.call_count == 3


@pytest.mark.asyncio
async def test_paginate_empty_results(collector: BaseCollector) -> None:
    """Test pagination with empty results."""
    mock_client = MagicMock()
    mock_client.some_method.return_value = {"Items": []}

    results = await collector.paginate_sync_call(
        mock_client, "some_method", result_key="Items"
    )

    assert results == []


@pytest.mark.asyncio
async def test_opt_in_region_access_denied(collector: BaseCollector) -> None:
    """Test that AccessDeniedException for opt-in regions is handled gracefully."""
    from botocore.exceptions import ClientError

    error_response = {"Error": {"Code": "AccessDeniedException", "Message": "Region not enabled"}}
    mock_error = ClientError(error_response, "DescribeAlarms")
    mock_error.response = error_response  # type: ignore[attr-defined]

    with patch("src.collectors.base_collector.get_client", side_effect=mock_error):
        client = await collector.get_client_for_region(
            "cloudwatch", "123456789012", "ap-east-1",
            "arn:aws:iam::123456789012:role/Test", "ext-id",
        )

    assert client is None


@pytest.mark.asyncio
async def test_collect_all_regions_skips_failed(collector: BaseCollector) -> None:
    """Test that collect_all_regions skips failed regions."""
    from botocore.exceptions import ClientError

    call_count = 0

    async def mock_collect(client: object, region: str, account_id: str) -> list[str]:
        nonlocal call_count
        call_count += 1
        return [f"resource-{region}"]

    # Mock get_client to succeed for some regions, fail for others
    error_response = {"Error": {"Code": "AccessDeniedException", "Message": "no"}}

    async def mock_get_client(
        service: str, account_id: str, region: str,
        role_arn: str, external_id: str,
    ) -> MagicMock | None:
        if region == "ap-east-1":
            e = ClientError(error_response, "op")
            e.response = error_response  # type: ignore[attr-defined]
            raise e
        return MagicMock()

    with (
        patch.object(collector, "get_client_for_region", side_effect=mock_get_client),
        patch.object(collector, "get_regions", return_value=["us-east-1", "ap-east-1", "eu-west-1"]),
    ):
        results = await collector.collect_all_regions(
            "config", "123456789012",
            "arn:aws:iam::123456789012:role/Test", "ext-id",
            mock_collect,
        )

    assert "us-east-1" in results
    assert "ap-east-1" not in results
    assert "eu-west-1" in results
