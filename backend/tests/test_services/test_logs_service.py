"""Unit tests for logs_service."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.services.logs_service import (
    LogsService,
    _get_candidate_log_groups,
    _sanitize_filter,
)


class TestSanitizeFilter:
    def test_empty_string(self) -> None:
        assert _sanitize_filter("") == ""

    def test_valid_filter(self) -> None:
        assert _sanitize_filter("ERROR") == "ERROR"

    def test_alphanumeric_with_spaces(self) -> None:
        assert _sanitize_filter("timeout error 500") == "timeout error 500"

    def test_too_long(self) -> None:
        assert _sanitize_filter("x" * 257) == ""

    def test_invalid_characters(self) -> None:
        # Backtick not in allowlist
        assert _sanitize_filter("test`injection") == ""

    def test_valid_special_chars(self) -> None:
        assert _sanitize_filter("key=value @timestamp") == "key=value @timestamp"


class TestGetCandidateLogGroups:
    def test_lambda(self) -> None:
        result = _get_candidate_log_groups("AWS::Lambda::Function", "my-func")
        assert result == ["/aws/lambda/my-func"]

    def test_ecs(self) -> None:
        result = _get_candidate_log_groups("AWS::ECS::Service", "my-service")
        assert len(result) == 2
        assert "/ecs/my-service" in result

    def test_rds(self) -> None:
        result = _get_candidate_log_groups("AWS::RDS::DBInstance", "mydb")
        assert len(result) == 4
        assert "/aws/rds/instance/mydb/error" in result

    def test_unknown_type(self) -> None:
        result = _get_candidate_log_groups("AWS::Unknown::Type", "foo")
        assert result == []


class TestLogsService:
    @pytest.fixture
    def service(self) -> LogsService:
        return LogsService()

    @pytest.mark.asyncio
    async def test_get_resource_logs_success(self, service: LogsService) -> None:
        mock_client = MagicMock()
        mock_client.describe_log_groups.return_value = {
            "logGroups": [{"logGroupName": "/aws/lambda/my-func"}]
        }
        mock_client.filter_log_events.return_value = {
            "events": [
                {
                    "timestamp": 1700000000000,
                    "message": "Hello world",
                    "logStreamName": "stream-1",
                    "ingestionTime": 1700000001000,
                }
            ],
            "nextForwardToken": "next-abc",
        }

        with patch(
            "src.services.logs_service.get_client",
            new_callable=AsyncMock,
            return_value=mock_client,
        ):
            result = await service.get_resource_logs(
                resource_id="func-123",
                resource_type="AWS::Lambda::Function",
                resource_name="my-func",
                region="us-east-1",
                account_id="123456789012",
                role_arn="arn:role",
                external_id="ext",
            )

        assert result.log_group == "/aws/lambda/my-func"
        assert len(result.entries) == 1
        assert result.entries[0].message == "Hello world"
        assert result.next_token == "next-abc"

    @pytest.mark.asyncio
    async def test_get_resource_logs_no_log_group(self, service: LogsService) -> None:
        mock_client = MagicMock()
        mock_client.describe_log_groups.return_value = {"logGroups": []}

        with patch(
            "src.services.logs_service.get_client",
            new_callable=AsyncMock,
            return_value=mock_client,
        ):
            result = await service.get_resource_logs(
                resource_id="unknown-123",
                resource_type="AWS::Unknown::Type",
                resource_name="unknown",
                region="us-east-1",
                account_id="123456789012",
                role_arn="",
                external_id="",
            )

        assert result.log_group == ""
        assert len(result.entries) == 0

    @pytest.mark.asyncio
    async def test_get_resource_logs_exception(self, service: LogsService) -> None:
        with patch(
            "src.services.logs_service.get_client",
            new_callable=AsyncMock,
            side_effect=Exception("connection error"),
        ):
            result = await service.get_resource_logs(
                resource_id="func-123",
                resource_type="AWS::Lambda::Function",
                resource_name="my-func",
                region="us-east-1",
                account_id="123456789012",
                role_arn="",
                external_id="",
            )

        assert result.log_group == ""
        assert len(result.entries) == 0

    @pytest.mark.asyncio
    async def test_query_resource_logs_invalid_filter(self, service: LogsService) -> None:
        result = await service.query_resource_logs(
            resource_id="func-123",
            resource_type="AWS::Lambda::Function",
            resource_name="my-func",
            region="us-east-1",
            account_id="123456789012",
            role_arn="",
            external_id="",
            query_string="test`injection",
        )
        assert result.status == "error"
        assert len(result.results) == 0

    @pytest.mark.asyncio
    async def test_query_resource_logs_success(self, service: LogsService) -> None:
        mock_client = MagicMock()
        mock_client.describe_log_groups.return_value = {
            "logGroups": [{"logGroupName": "/aws/lambda/my-func"}]
        }
        mock_client.start_query.return_value = {"queryId": "q-123"}
        mock_client.get_query_results.return_value = {
            "status": "Complete",
            "results": [
                [
                    {"field": "@timestamp", "value": "2024-01-01T00:00:00Z"},
                    {"field": "@message", "value": "test log message"},
                ]
            ],
        }

        with patch(
            "src.services.logs_service.get_client",
            new_callable=AsyncMock,
            return_value=mock_client,
        ):
            result = await service.query_resource_logs(
                resource_id="func-123",
                resource_type="AWS::Lambda::Function",
                resource_name="my-func",
                region="us-east-1",
                account_id="123456789012",
                role_arn="",
                external_id="",
                query_string="test",
            )

        assert result.query_id == "q-123"
        assert result.status == "complete"
        assert len(result.results) == 1
        assert result.results[0].message == "test log message"

    @pytest.mark.asyncio
    async def test_limit_clamping(self, service: LogsService) -> None:
        mock_client = MagicMock()
        mock_client.describe_log_groups.return_value = {
            "logGroups": [{"logGroupName": "/aws/lambda/my-func"}]
        }
        mock_client.filter_log_events.return_value = {"events": []}

        with patch(
            "src.services.logs_service.get_client",
            new_callable=AsyncMock,
            return_value=mock_client,
        ):
            await service.get_resource_logs(
                resource_id="func-123",
                resource_type="AWS::Lambda::Function",
                resource_name="my-func",
                region="us-east-1",
                account_id="123456789012",
                role_arn="",
                external_id="",
                limit=9999,
            )

        # Verify limit was clamped to 500
        call_kwargs = mock_client.filter_log_events.call_args
        assert call_kwargs is not None
        assert call_kwargs[1]["limit"] == 500
