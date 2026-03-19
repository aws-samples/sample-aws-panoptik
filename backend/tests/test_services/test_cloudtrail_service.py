"""Unit tests for cloudtrail_service."""

import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from src.services.cloudtrail_service import CloudTrailService


class TestCloudTrailService:
    @pytest.fixture
    def service(self) -> CloudTrailService:
        return CloudTrailService()

    def _mock_event(self, **overrides: object) -> dict[str, object]:
        base = {
            "EventName": "StopInstances",
            "EventTime": datetime(2024, 1, 15, 10, 30, tzinfo=UTC),
            "Username": "admin-user",
            "EventSource": "ec2.amazonaws.com",
            "CloudTrailEvent": json.dumps({
                "sourceIPAddress": "10.0.0.1",
                "readOnly": False,
                "errorCode": None,
                "errorMessage": None,
            }),
        }
        base.update(overrides)
        return base

    @pytest.mark.asyncio
    async def test_get_resource_activity_cache_hit(
        self, service: CloudTrailService
    ) -> None:
        cached_data = {
            "resource_id": "i-0abc123",
            "events": [
                {
                    "event_name": "StopInstances",
                    "event_time": "2024-01-15T10:30:00+00:00",
                    "username": "admin",
                    "source_ip": "",
                    "event_source": "ec2.amazonaws.com",
                    "read_only": False,
                    "error_code": None,
                    "error_message": None,
                }
            ],
            "cached_at": "2024-01-15T10:45:00+00:00",
        }

        with patch(
            "src.services.cloudtrail_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=cached_data,
        ):
            result = await service.get_resource_activity(
                resource_id="i-0abc123",
                resource_name="test-instance",
                region="us-east-1",
                account_id="123456789012",
                role_arn="",
                external_id="",
            )

        assert result.resource_id == "i-0abc123"
        assert len(result.events) == 1
        assert result.cached_at == "2024-01-15T10:45:00+00:00"

    @pytest.mark.asyncio
    async def test_get_resource_activity_cache_miss(
        self, service: CloudTrailService
    ) -> None:
        mock_client = MagicMock()
        mock_client.lookup_events.return_value = {
            "Events": [self._mock_event()]
        }

        with (
            patch(
                "src.services.cloudtrail_service.cache_get_json",
                new_callable=AsyncMock,
                return_value=None,
            ),
            patch(
                "src.services.cloudtrail_service.cache_set_json",
                new_callable=AsyncMock,
                return_value=True,
            ),
            patch(
                "src.services.cloudtrail_service.get_client",
                new_callable=AsyncMock,
                return_value=mock_client,
            ),
        ):
            result = await service.get_resource_activity(
                resource_id="i-0abc123",
                resource_name="test-instance",
                region="us-east-1",
                account_id="123456789012",
                role_arn="arn:role",
                external_id="ext",
            )

        assert result.resource_id == "i-0abc123"
        assert len(result.events) == 1
        assert result.events[0].event_name == "StopInstances"
        assert result.events[0].username == "admin-user"
        assert not result.events[0].read_only
        assert result.cached_at is not None

    @pytest.mark.asyncio
    async def test_throttle_serves_stale_cache(
        self, service: CloudTrailService
    ) -> None:
        error_response = {
            "Error": {"Code": "ThrottlingException", "Message": "Rate exceeded"}
        }
        mock_client = MagicMock()
        mock_client.lookup_events.side_effect = ClientError(
            error_response, "LookupEvents"
        )

        stale_data = {
            "resource_id": "i-0abc123",
            "events": [],
            "cached_at": "2024-01-15T09:00:00+00:00",
        }

        call_count = 0

        async def cache_side_effect(key: str) -> dict[str, object] | None:
            nonlocal call_count
            call_count += 1
            # First call returns None (miss), second returns stale
            if call_count <= 1:
                return None
            return stale_data

        with (
            patch(
                "src.services.cloudtrail_service.cache_get_json",
                new_callable=AsyncMock,
                side_effect=cache_side_effect,
            ),
            patch(
                "src.services.cloudtrail_service.get_client",
                new_callable=AsyncMock,
                return_value=mock_client,
            ),
        ):
            result = await service.get_resource_activity(
                resource_id="i-0abc123",
                resource_name="test-instance",
                region="us-east-1",
                account_id="123456789012",
                role_arn="",
                external_id="",
            )

        assert result.resource_id == "i-0abc123"
        assert result.cached_at == "2024-01-15T09:00:00+00:00"

    @pytest.mark.asyncio
    async def test_error_event_parsing(self, service: CloudTrailService) -> None:
        error_event = self._mock_event(
            EventName="RunInstances",
            CloudTrailEvent=json.dumps({
                "sourceIPAddress": "10.0.0.2",
                "readOnly": False,
                "errorCode": "UnauthorizedAccess",
                "errorMessage": "Not authorized",
            }),
        )

        mock_client = MagicMock()
        mock_client.lookup_events.return_value = {"Events": [error_event]}

        with (
            patch(
                "src.services.cloudtrail_service.cache_get_json",
                new_callable=AsyncMock,
                return_value=None,
            ),
            patch(
                "src.services.cloudtrail_service.cache_set_json",
                new_callable=AsyncMock,
                return_value=True,
            ),
            patch(
                "src.services.cloudtrail_service.get_client",
                new_callable=AsyncMock,
                return_value=mock_client,
            ),
        ):
            result = await service.get_resource_activity(
                resource_id="i-0abc123",
                resource_name="test-instance",
                region="us-east-1",
                account_id="123456789012",
                role_arn="",
                external_id="",
            )

        assert len(result.events) == 1
        assert result.events[0].error_code == "UnauthorizedAccess"
        assert result.events[0].error_message == "Not authorized"

    @pytest.mark.asyncio
    async def test_days_clamping(self, service: CloudTrailService) -> None:
        mock_client = MagicMock()
        mock_client.lookup_events.return_value = {"Events": []}

        with (
            patch(
                "src.services.cloudtrail_service.cache_get_json",
                new_callable=AsyncMock,
                return_value=None,
            ),
            patch(
                "src.services.cloudtrail_service.cache_set_json",
                new_callable=AsyncMock,
                return_value=True,
            ),
            patch(
                "src.services.cloudtrail_service.get_client",
                new_callable=AsyncMock,
                return_value=mock_client,
            ),
        ):
            result = await service.get_resource_activity(
                resource_id="i-0abc123",
                resource_name="test-instance",
                region="us-east-1",
                account_id="123456789012",
                role_arn="",
                external_id="",
                days=999,
            )

        assert result.resource_id == "i-0abc123"

    @pytest.mark.asyncio
    async def test_general_exception_serves_stale(
        self, service: CloudTrailService
    ) -> None:
        stale_data = {
            "resource_id": "i-0abc123",
            "events": [],
            "cached_at": "2024-01-15T09:00:00+00:00",
        }

        call_count = 0

        async def cache_side_effect(key: str) -> dict[str, object] | None:
            nonlocal call_count
            call_count += 1
            if call_count <= 1:
                return None
            return stale_data

        with (
            patch(
                "src.services.cloudtrail_service.cache_get_json",
                new_callable=AsyncMock,
                side_effect=cache_side_effect,
            ),
            patch(
                "src.services.cloudtrail_service.get_client",
                new_callable=AsyncMock,
                side_effect=Exception("network error"),
            ),
        ):
            result = await service.get_resource_activity(
                resource_id="i-0abc123",
                resource_name="test-instance",
                region="us-east-1",
                account_id="123456789012",
                role_arn="",
                external_id="",
            )

        assert result.cached_at == "2024-01-15T09:00:00+00:00"
