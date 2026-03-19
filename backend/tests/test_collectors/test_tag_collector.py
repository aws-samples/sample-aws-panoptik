"""Tests for tag collector: Resource Groups Tagging API mocking."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.collectors.tag_collector import TagCollector


@pytest.mark.asyncio
async def test_run_calculates_compliance() -> None:
    """Test that run() calculates compliance correctly."""
    collector = TagCollector()

    mock_client = MagicMock()
    mock_client.get_resources.return_value = {
        "ResourceTagMappingList": [
            {
                "ResourceARN": "arn:aws:s3:::bucket-1",
                "Tags": [
                    {"Key": "Environment", "Value": "prod"},
                    {"Key": "Team", "Value": "platform"},
                    {"Key": "CostCenter", "Value": "123"},
                ],
            },
            {
                "ResourceARN": "arn:aws:ec2:us-east-1:123:instance/i-abc",
                "Tags": [
                    {"Key": "Environment", "Value": "dev"},
                ],
            },
        ],
        "PaginationToken": "",
    }

    with (
        patch.object(
            collector, "get_accounts",
            return_value=[{
                "account_id": "123",
                "role_arn": "arn:aws:iam::123:role/Test",
                "external_id": "ext-id",
            }],
        ),
        patch.object(collector, "get_regions", return_value=["us-east-1"]),
        patch.object(
            collector, "get_client_for_region",
            return_value=mock_client,
        ),
        patch(
            "src.collectors.tag_collector.cache_set_json",
            new_callable=AsyncMock,
        ) as mock_cache,
        patch("src.collectors.tag_collector.settings") as mock_settings,
    ):
        mock_settings.required_tags = "Environment,Team,CostCenter"
        await collector.run()

    # Should cache compliance summary and non-compliant list
    assert mock_cache.call_count >= 2

    # Find the compliance summary call
    compliance_call = None
    for call in mock_cache.call_args_list:
        if call[0][0] == "tags:compliance:123":
            compliance_call = call
            break

    assert compliance_call is not None
    data = compliance_call[0][1]
    assert data["total_resources"] == 2
    assert data["compliant_resources"] == 1
    assert data["compliance_percentage"] == 50.0
    assert data["missing_tags"]["Team"] == 1
    assert data["missing_tags"]["CostCenter"] == 1


@pytest.mark.asyncio
async def test_run_no_required_tags() -> None:
    """Test that run() skips when no required tags configured."""
    collector = TagCollector()

    with (
        patch.object(
            collector, "get_accounts",
            return_value=[{
                "account_id": "123",
                "role_arn": "",
                "external_id": "",
            }],
        ),
        patch("src.collectors.tag_collector.settings") as mock_settings,
        patch(
            "src.collectors.tag_collector.cache_set_json",
            new_callable=AsyncMock,
        ) as mock_cache,
    ):
        mock_settings.required_tags = ""
        await collector.run()

    assert mock_cache.call_count == 0
