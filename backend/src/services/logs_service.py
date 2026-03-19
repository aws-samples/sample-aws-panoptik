"""CloudWatch Logs service: log group discovery, FilterLogEvents, Logs Insights."""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from src.models.logs import LogEntry, LogQueryResponse, LogsResponse
from src.utils.aws_client import get_client

logger = logging.getLogger(__name__)

# Strict allowlist for user filter input in Logs Insights queries
_FILTER_ALLOWLIST = re.compile(r"^[a-zA-Z0-9\s\-_./:\\@#=<>!\"'()*,\[\]{}]+$")
_MAX_FILTER_LENGTH = 256

# Log group path mappings by resource type
LOG_GROUP_MAPPINGS: dict[str, list[str]] = {
    "AWS::Lambda::Function": ["/aws/lambda/{name}"],
    "AWS::ECS::Service": [
        "/ecs/{name}",
        "/aws/ecs/containerinsight/{name}",
    ],
    "AWS::RDS::DBInstance": [
        "/aws/rds/instance/{name}/error",
        "/aws/rds/instance/{name}/general",
        "/aws/rds/instance/{name}/slowquery",
        "/aws/rds/instance/{name}/audit",
    ],
    "AWS::ApiGateway::RestApi": [
        "API-Gateway-Execution-Logs_{name}/prod",
        "API-Gateway-Execution-Logs_{name}/staging",
        "API-Gateway-Execution-Logs_{name}/dev",
    ],
    "AWS::ECS::Cluster": [
        "/aws/ecs/containerinsights/{name}/performance",
        "/aws/ecs/containerinsights/{name}",
        "/ecs/{name}",
        "/aws/ecs/{name}",
    ],
    "AWS::OpenSearch::Domain": [
        "/aws/opensearch/{name}/app",
        "/aws/opensearch/{name}/audit",
        "/aws/opensearch/{name}/index-slow",
        "/aws/opensearch/{name}/search-slow",
        "/aws/aes/domains/{name}",
    ],
}


def _sanitize_filter(user_filter: str) -> str:
    """Validate and sanitize user filter input for Logs Insights queries.

    Uses strict allowlist regex. Returns empty string if invalid.
    """
    if not user_filter:
        return ""
    if len(user_filter) > _MAX_FILTER_LENGTH:
        return ""
    if not _FILTER_ALLOWLIST.match(user_filter):
        return ""
    return user_filter


def _get_candidate_log_groups(resource_type: str, resource_name: str) -> list[str]:
    """Get candidate log group paths for a resource type and name."""
    templates = LOG_GROUP_MAPPINGS.get(resource_type, [])
    return [t.format(name=resource_name) for t in templates]


class LogsService:
    """Service for fetching CloudWatch Logs."""

    async def discover_ecs_service_log_groups(
        self,
        service_arn: str,
        region: str,
        account_id: str,
        role_arn: str,
        external_id: str,
    ) -> list[str]:
        """Discover log groups from ECS service task definition logConfiguration.

        ECS log groups are user-defined in task definitions, not predictable from
        service names. This inspects the actual task definition to find them.
        """
        try:
            # Parse cluster and service from ARN
            # Format: arn:aws:ecs:{region}:{account}:service/{cluster}/{service}
            arn_parts = service_arn.split(":service/", 1)
            if len(arn_parts) < 2:
                return []
            path_parts = arn_parts[1].split("/")
            if len(path_parts) < 2:
                return []  # Old short ARN format — no cluster name

            cluster_name = path_parts[0]
            service_name = path_parts[1]

            ecs_client = await get_client(
                "ecs", account_id, region, role_arn, external_id
            )

            # Get the service's current task definition
            svc_resp = await asyncio.to_thread(
                ecs_client.describe_services,
                cluster=cluster_name,
                services=[service_name],
            )
            services = svc_resp.get("services", [])
            if not services:
                return []

            task_def_arn = services[0].get("taskDefinition", "")
            if not task_def_arn:
                return []

            # Get the task definition's logConfiguration
            td_resp = await asyncio.to_thread(
                ecs_client.describe_task_definition,
                taskDefinition=task_def_arn,
            )
            task_def = td_resp.get("taskDefinition", {})
            containers = task_def.get("containerDefinitions", [])

            log_groups: list[str] = []
            for container in containers:
                log_config = container.get("logConfiguration", {})
                if log_config.get("logDriver") == "awslogs":
                    lg = log_config.get("options", {}).get("awslogs-group", "")
                    if lg and lg not in log_groups:
                        log_groups.append(lg)

            return log_groups
        except Exception:
            logger.warning(
                "ECS log group discovery failed for %s", service_arn, exc_info=True
            )
            return []

    async def get_resource_logs(
        self,
        resource_id: str,
        resource_type: str,
        resource_name: str,
        resource_arn: str = "",
        region: str = "",
        account_id: str = "",
        role_arn: str = "",
        external_id: str = "",
        limit: int = 100,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        filter_pattern: str = "",
        next_token: str | None = None,
    ) -> LogsResponse:
        """Get log events for a resource via FilterLogEvents."""
        limit = max(1, min(limit, 500))

        if end_time is None:
            end_time = datetime.now(tz=UTC)
        if start_time is None:
            start_time = end_time - timedelta(hours=1)

        try:
            client = await get_client(
                "logs", account_id, region, role_arn, external_id
            )

            # For ECS Services, discover log groups from task definition
            if resource_type == "AWS::ECS::Service" and resource_arn:
                discovered = await self.discover_ecs_service_log_groups(
                    service_arn=resource_arn,
                    region=region,
                    account_id=account_id,
                    role_arn=role_arn,
                    external_id=external_id,
                )
                candidates = discovered or _get_candidate_log_groups(resource_type, resource_name)
            else:
                candidates = _get_candidate_log_groups(resource_type, resource_name)
            log_group = await self._find_log_group(client, candidates, resource_name)

            if not log_group:
                return LogsResponse(log_group="", entries=[])

            kwargs: dict[str, Any] = {
                "logGroupName": log_group,
                "startTime": int(start_time.timestamp() * 1000),
                "endTime": int(end_time.timestamp() * 1000),
                "limit": limit,
            }
            if filter_pattern:
                kwargs["filterPattern"] = filter_pattern
            if next_token:
                kwargs["nextToken"] = next_token

            response = await asyncio.to_thread(
                client.filter_log_events, **kwargs
            )

            entries = [
                LogEntry(
                    timestamp=datetime.fromtimestamp(
                        evt.get("timestamp", 0) / 1000, tz=UTC
                    ).isoformat(),
                    message=evt.get("message", ""),
                    log_stream=evt.get("logStreamName", ""),
                    ingestion_time=datetime.fromtimestamp(
                        evt.get("ingestionTime", 0) / 1000, tz=UTC
                    ).isoformat(),
                )
                for evt in response.get("events", [])
            ]

            return LogsResponse(
                log_group=log_group,
                entries=entries,
                next_token=response.get("nextForwardToken"),
            )

        except Exception:
            logger.error(
                "Failed to fetch logs for %s in %s",
                resource_id,
                region,
                exc_info=True,
            )
            return LogsResponse(log_group="", entries=[])

    async def query_resource_logs(
        self,
        resource_id: str,
        resource_type: str,
        resource_name: str,
        resource_arn: str = "",
        region: str = "",
        account_id: str = "",
        role_arn: str = "",
        external_id: str = "",
        query_string: str = "",
        limit: int = 100,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> LogQueryResponse:
        """Run a Logs Insights query for a resource."""
        limit = max(1, min(limit, 500))

        sanitized = _sanitize_filter(query_string)
        if not sanitized:
            return LogQueryResponse(
                query_id="", status="error", results=[]
            )

        if end_time is None:
            end_time = datetime.now(tz=UTC)
        if start_time is None:
            start_time = end_time - timedelta(hours=1)

        try:
            client = await get_client(
                "logs", account_id, region, role_arn, external_id
            )

            # For ECS Services, discover log groups from task definition
            if resource_type == "AWS::ECS::Service" and resource_arn:
                discovered = await self.discover_ecs_service_log_groups(
                    service_arn=resource_arn,
                    region=region,
                    account_id=account_id,
                    role_arn=role_arn,
                    external_id=external_id,
                )
                candidates = discovered or _get_candidate_log_groups(resource_type, resource_name)
            else:
                candidates = _get_candidate_log_groups(resource_type, resource_name)
            log_group = await self._find_log_group(client, candidates, resource_name)

            if not log_group:
                return LogQueryResponse(
                    query_id="", status="no_log_group", results=[]
                )

            insights_query = (
                f"fields @timestamp, @message"
                f" | filter @message like /{sanitized}/"
                f" | sort @timestamp desc"
                f" | limit {limit}"
            )

            start_resp = await asyncio.to_thread(
                client.start_query,
                logGroupName=log_group,
                startTime=int(start_time.timestamp()),
                endTime=int(end_time.timestamp()),
                queryString=insights_query,
            )

            query_id = start_resp["queryId"]

            # Poll for results with backoff (max 10s total)
            results: list[LogEntry] = []
            status = "Running"
            total_wait = 0.0
            wait = 0.5
            while status == "Running" and total_wait < 10:
                await asyncio.sleep(wait)
                total_wait += wait
                wait = min(wait * 1.5, 3)

                result_resp = await asyncio.to_thread(
                    client.get_query_results, queryId=query_id
                )
                status = result_resp.get("status", "Unknown")

                if status == "Complete":
                    for row in result_resp.get("results", []):
                        fields = {f["field"]: f["value"] for f in row}
                        results.append(
                            LogEntry(
                                timestamp=fields.get("@timestamp", ""),
                                message=fields.get("@message", ""),
                            )
                        )

            return LogQueryResponse(
                query_id=query_id, status=status.lower(), results=results
            )

        except Exception:
            logger.error(
                "Failed to query logs for %s in %s",
                resource_id,
                region,
                exc_info=True,
            )
            return LogQueryResponse(query_id="", status="error", results=[])

    async def _find_log_group(
        self,
        client: Any,
        candidates: list[str],
        resource_name: str,
    ) -> str:
        """Find an existing log group from candidates, with fallback search."""
        for candidate in candidates:
            try:
                response = await asyncio.to_thread(
                    client.describe_log_groups,
                    logGroupNamePrefix=candidate,
                    limit=1,
                )
                groups = response.get("logGroups", [])
                if groups:
                    return str(groups[0]["logGroupName"])
            except Exception:
                continue

        # Fallback: search by resource name
        if resource_name:
            try:
                response = await asyncio.to_thread(
                    client.describe_log_groups,
                    logGroupNamePrefix=f"/aws/{resource_name}",
                    limit=1,
                )
                groups = response.get("logGroups", [])
                if groups:
                    return str(groups[0]["logGroupName"])
            except Exception:
                pass

        return ""
