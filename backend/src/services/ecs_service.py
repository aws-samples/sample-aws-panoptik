"""ECS service: orchestrates ECS data retrieval from cache and metrics queries."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any

import boto3
import botocore.exceptions

from src.config import settings
from src.models.container import (
    ContainerHierarchy,
    ContainerMetrics,
    EcsClusterSummary,
    EcsServiceDetail,
    EcsTaskDetail,
    LogAnalysis,
)
from src.models.logs import LogEntry, LogsResponse
from src.services.cache_service import cache_get_json
from src.services.logs_service import LogsService
from src.utils.aws_client import get_client

logger = logging.getLogger(__name__)

_logs_service = LogsService()

_ERROR_PATTERN = re.compile(
    r"\b(WARN|WARNING|ERROR|FATAL|CRITICAL|Traceback|panic:|Exception)\b", re.IGNORECASE
)

# Period string to timedelta mapping
_PERIOD_MAP = {
    "1h": timedelta(hours=1),
    "6h": timedelta(hours=6),
    "1d": timedelta(days=1),
}


class EcsService:
    """Service layer for ECS container data."""

    async def get_clusters(
        self,
        account_id: str | None = None,
        region: str | None = None,
    ) -> list[EcsClusterSummary]:
        """Get all cached ECS clusters, optionally filtered."""
        clusters: list[EcsClusterSummary] = []

        # Scan Redis for cached cluster lists
        # Pattern: ecs:clusters:{account_id}:{region}
        from src.services.cache_service import get_redis_client

        client = await get_redis_client()
        if client is None:
            return clusters

        # Use SCAN to find matching keys
        pattern = "ecs:clusters:*"
        cursor = 0
        while True:
            cursor, keys = await client.scan(cursor, match=pattern, count=100)
            for key in keys:
                # Parse account_id and region from key
                parts = key.split(":")
                if len(parts) < 4:
                    continue
                key_account = parts[2]
                key_region = parts[3]

                # Apply filters
                if account_id and key_account != account_id:
                    continue
                if region and key_region != region:
                    continue

                data = await cache_get_json(key)
                if data and isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            clusters.append(EcsClusterSummary(**item))

            if cursor == 0:
                break

        return clusters

    async def get_cluster_detail(
        self, cluster_arn: str
    ) -> ContainerHierarchy | None:
        """Get cluster with its services."""
        # Find cluster in cache by scanning
        clusters = await self.get_clusters()
        cluster = next(
            (c for c in clusters if c.cluster_arn == cluster_arn), None
        )
        if cluster is None:
            return None

        # Get services for this cluster
        services_data = await cache_get_json(
            f"ecs:cluster:{cluster_arn}:services"
        )
        services: list[EcsServiceDetail] = []
        if services_data and isinstance(services_data, list):
            for item in services_data:
                if isinstance(item, dict):
                    services.append(EcsServiceDetail(**item))

        return ContainerHierarchy(cluster=cluster, services=services)

    async def get_service_detail(
        self, service_arn: str
    ) -> EcsServiceDetail | None:
        """Get cached service detail."""
        data = await cache_get_json(f"ecs:service:{service_arn}")
        if data and isinstance(data, dict):
            return EcsServiceDetail(**data)
        return None

    async def get_service_tasks(
        self, service_arn: str
    ) -> list[EcsTaskDetail]:
        """Get cached tasks for a service."""
        data = await cache_get_json(f"ecs:tasks:{service_arn}")
        tasks: list[EcsTaskDetail] = []
        if data and isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    tasks.append(EcsTaskDetail(**item))
        return tasks

    async def get_task_detail(self, task_arn: str) -> EcsTaskDetail | None:
        """Find a task by ARN across all cached service tasks."""
        from src.services.cache_service import get_redis_client

        client = await get_redis_client()
        if client is None:
            return None

        cursor = 0
        while True:
            cursor, keys = await client.scan(
                cursor, match="ecs:tasks:*", count=100
            )
            for key in keys:
                data = await cache_get_json(key)
                if data and isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and item.get("task_arn") == task_arn:
                            return EcsTaskDetail(**item)
            if cursor == 0:
                break

        return None

    async def get_container_metrics(
        self,
        cluster_name: str,
        service_name: str,
        period: str = "1h",
    ) -> list[ContainerMetrics]:
        """Get Container Insights metrics from CloudWatch."""
        delta = _PERIOD_MAP.get(period, timedelta(hours=1))
        end_time = datetime.now(UTC)
        start_time = end_time - delta

        # Determine metric period (data point interval)
        if delta <= timedelta(hours=1):
            metric_period = 60  # 1 minute
        elif delta <= timedelta(hours=6):
            metric_period = 300  # 5 minutes
        else:
            metric_period = 900  # 15 minutes

        try:
            # Use default region client for CloudWatch
            from src.services.account_service import get_enabled_accounts

            accounts = get_enabled_accounts()
            if not accounts:
                return []

            account = accounts[0]
            cw_client = await get_client(
                "cloudwatch",
                account.account_id,
                settings.aws_region,
                account.role_arn,
                account.external_id,
            )

            # Query Container Insights metrics
            metric_queries = [
                {
                    "Id": "cpu",
                    "MetricStat": {
                        "Metric": {
                            "Namespace": "ECS/ContainerInsights",
                            "MetricName": "CpuUtilized",
                            "Dimensions": [
                                {"Name": "ClusterName", "Value": cluster_name},
                                {"Name": "ServiceName", "Value": service_name},
                            ],
                        },
                        "Period": metric_period,
                        "Stat": "Average",
                    },
                },
                {
                    "Id": "memory",
                    "MetricStat": {
                        "Metric": {
                            "Namespace": "ECS/ContainerInsights",
                            "MetricName": "MemoryUtilized",
                            "Dimensions": [
                                {"Name": "ClusterName", "Value": cluster_name},
                                {"Name": "ServiceName", "Value": service_name},
                            ],
                        },
                        "Period": metric_period,
                        "Stat": "Average",
                    },
                },
                {
                    "Id": "network_rx",
                    "MetricStat": {
                        "Metric": {
                            "Namespace": "ECS/ContainerInsights",
                            "MetricName": "NetworkRxBytes",
                            "Dimensions": [
                                {"Name": "ClusterName", "Value": cluster_name},
                                {"Name": "ServiceName", "Value": service_name},
                            ],
                        },
                        "Period": metric_period,
                        "Stat": "Sum",
                    },
                },
                {
                    "Id": "network_tx",
                    "MetricStat": {
                        "Metric": {
                            "Namespace": "ECS/ContainerInsights",
                            "MetricName": "NetworkTxBytes",
                            "Dimensions": [
                                {"Name": "ClusterName", "Value": cluster_name},
                                {"Name": "ServiceName", "Value": service_name},
                            ],
                        },
                        "Period": metric_period,
                        "Stat": "Sum",
                    },
                },
            ]

            response = await asyncio.to_thread(
                cw_client.get_metric_data,
                MetricDataQueries=metric_queries,
                StartTime=start_time,
                EndTime=end_time,
            )

            results = response.get("MetricDataResults", [])
            metrics_by_id: dict[str, dict[str, Any]] = {}
            for result in results:
                metrics_by_id[result["Id"]] = {
                    "values": result.get("Values", []),
                    "timestamps": [
                        ts.isoformat() for ts in result.get("Timestamps", [])
                    ],
                }

            cpu_data = metrics_by_id.get("cpu", {})
            timestamps = cpu_data.get("timestamps", [])

            return [
                ContainerMetrics(
                    container_name=f"{cluster_name}/{service_name}",
                    cpu_utilization=metrics_by_id.get("cpu", {}).get("values", []),
                    memory_utilization=metrics_by_id.get("memory", {}).get("values", []),
                    network_rx_bytes=metrics_by_id.get("network_rx", {}).get("values", []),
                    network_tx_bytes=metrics_by_id.get("network_tx", {}).get("values", []),
                    timestamps=timestamps,
                )
            ]

        except Exception:
            logger.warning(
                "Failed to get Container Insights metrics for %s/%s",
                cluster_name,
                service_name,
                exc_info=True,
            )
            return []

    async def _discover_log_group(
        self, service_arn: str, container_name: str
    ) -> tuple[str, str, str]:
        """Discover log group, stream prefix, and region from cached task data.

        Returns (log_group, log_stream_prefix, log_region).
        First checks cached task containers for logConfiguration data.
        Falls back to querying the task definition directly if needed.
        """
        tasks = await self.get_service_tasks(service_arn)
        logger.debug(
            "Log discovery for %s/%s: found %d cached tasks",
            service_arn,
            container_name,
            len(tasks),
        )
        for task in tasks:
            for container in task.containers:
                if container_name and container.name != container_name:
                    continue
                if container.log_group:
                    logger.debug(
                        "Log discovery: found log_group=%s log_region=%s from cached container %s",
                        container.log_group,
                        container.log_region,
                        container.name,
                    )
                    return (
                        container.log_group,
                        container.log_stream,
                        container.log_region,
                    )

        logger.debug(
            "Log discovery: no log_group in cached containers for %s/%s, "
            "trying task definition API",
            service_arn,
            container_name,
        )

        # Fallback: try to get log config from task definition via API
        if tasks:
            task_def_arn = tasks[0].task_definition_arn
            # Extract region from task ARN (arn:aws:ecs:REGION:account:...)
            task_arn = tasks[0].task_arn
            arn_region = ""
            if task_arn:
                arn_parts = task_arn.split(":")
                if len(arn_parts) >= 4:
                    arn_region = arn_parts[3]

            if task_def_arn:
                try:
                    from src.services.account_service import get_enabled_accounts

                    accounts = get_enabled_accounts()
                    if accounts:
                        account = accounts[0]
                        # Use region from task ARN, not hardcoded
                        ecs_region = arn_region or "us-east-1"
                        client = await get_client(
                            "ecs",
                            account.account_id,
                            ecs_region,
                            account.role_arn,
                            account.external_id,
                        )
                        response = await asyncio.to_thread(
                            client.describe_task_definition,
                            taskDefinition=task_def_arn,
                        )
                        task_def = response.get("taskDefinition", {})
                        for cd in task_def.get("containerDefinitions", []):
                            if container_name and cd.get("name") != container_name:
                                continue
                            log_config = cd.get("logConfiguration", {})
                            if log_config.get("logDriver") == "awslogs":
                                log_opts = log_config.get("options", {})
                                log_group = log_opts.get("awslogs-group", "")
                                log_stream = log_opts.get("awslogs-stream-prefix", "")
                                log_region = log_opts.get("awslogs-region", ecs_region)
                                if log_group:
                                    return log_group, log_stream, log_region
                except Exception:
                    logger.warning(
                        "Failed to discover log group from task def %s",
                        task_def_arn,
                        exc_info=True,
                    )

        logger.debug(
            "Log discovery: no log_group found for %s/%s "
            "after all attempts, will try LogsService fallback",
            service_arn,
            container_name,
        )
        return "", "", ""

    async def get_container_logs(
        self,
        service_arn: str,
        cluster_name: str,
        container_name: str,
        limit: int = 100,
        hours: int = 1,
    ) -> LogsResponse:
        """Get container logs via CloudWatch Logs.

        Discovers the log group from cached task definition data,
        then queries CloudWatch Logs directly.
        """
        # Discover log group from cached task/container data
        log_group, log_stream_prefix, log_region = await self._discover_log_group(
            service_arn, container_name
        )

        if not log_group:
            logger.info(
                "No log group found for %s/%s, trying fallback",
                cluster_name,
                container_name,
            )
            # Fallback: try the LogsService discovery
            logger.debug(
                "Attempting LogsService fallback for %s/%s",
                cluster_name,
                container_name,
            )
            try:
                from src.services.account_service import get_enabled_accounts

                accounts = get_enabled_accounts()
                if not accounts:
                    logger.debug("LogsService fallback: no enabled accounts found")
                    return LogsResponse(log_group="", entries=[])

                account = accounts[0]
                return await _logs_service.get_resource_logs(
                    resource_id=cluster_name,
                    resource_type="AWS::ECS::Service",
                    resource_name=container_name or cluster_name,
                    region="us-east-1",
                    account_id=account.account_id,
                    role_arn=account.role_arn,
                    external_id=account.external_id,
                    limit=limit,
                )
            except Exception:
                logger.warning(
                    "Fallback log discovery failed for %s/%s",
                    cluster_name,
                    container_name,
                    exc_info=True,
                )
                return LogsResponse(log_group="", entries=[])

        # Query CloudWatch Logs directly with the discovered log group
        try:
            from src.services.account_service import get_enabled_accounts

            accounts = get_enabled_accounts()
            if not accounts:
                return LogsResponse(log_group=log_group, entries=[])

            account = accounts[0]
            logs_region = log_region or "us-east-1"
            client = await get_client(
                "logs",
                account.account_id,
                logs_region,
                account.role_arn,
                account.external_id,
            )

            end_time = datetime.now(UTC)
            start_time = end_time - timedelta(hours=hours)

            kwargs: dict[str, Any] = {
                "logGroupName": log_group,
                "startTime": int(start_time.timestamp() * 1000),
                "endTime": int(end_time.timestamp() * 1000),
                "limit": min(limit, 500),
            }
            # Filter by log stream prefix if available
            if log_stream_prefix and container_name:
                kwargs["logStreamNamePrefix"] = f"{log_stream_prefix}/{container_name}"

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
            logger.warning(
                "Failed to get container logs for %s/%s from %s",
                cluster_name,
                container_name,
                log_group,
                exc_info=True,
            )
            return LogsResponse(log_group=log_group, entries=[])

    async def analyze_logs(self, log_entries: list[str]) -> LogAnalysis:
        """Analyze error log entries using Amazon Bedrock Claude."""
        error_lines = [
            line for line in log_entries if _ERROR_PATTERN.search(line)
        ]
        if not error_lines:
            return LogAnalysis(error_count=0)

        # Limit to 50 error lines to avoid token overflow
        sample = error_lines[:50]
        prompt = (
            "Analyze these container log error and warning messages and provide:\n"
            "1. error_summary: A concise summary of what errors and warnings are occurring\n"
            "2. likely_cause: The most probable root cause\n"
            "3. recommended_fix: Specific steps to fix the issue\n\n"
            "Output ONLY valid JSON with keys: error_summary, likely_cause, recommended_fix\n\n"
            "Log entries:\n" + "\n".join(sample)
        )

        try:
            logger.info(
                "Invoking Amazon Bedrock model %s in region %s for log analysis (%d error lines)",
                settings.bedrock_model_id,
                settings.bedrock_region,
                len(error_lines),
            )
            client = boto3.client(
                "bedrock-runtime", region_name=settings.bedrock_region
            )
            body = json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 512,
                "messages": [{"role": "user", "content": prompt}],
            })

            response = await asyncio.to_thread(
                client.invoke_model,
                modelId=settings.bedrock_model_id,
                contentType="application/json",
                body=body,
            )

            result = json.loads(response["body"].read())
            content_blocks = result.get("content", [])
            if not content_blocks:
                logger.warning("Amazon Bedrock returned empty content for log analysis")
                return LogAnalysis(
                    error_count=len(error_lines),
                    error_summary=f"Found {len(error_lines)} error(s) in logs",
                    likely_cause="AI analysis unavailable — Amazon Bedrock returned empty response",
                    recommended_fix="Check Amazon Bedrock model access and IAM permissions, or review logs manually",
                )
            text = content_blocks[0].get("text", "")
            logger.debug("Amazon Bedrock response text: %s", text[:500])

            json_match = re.search(r"\{.*\}", text, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group())
                return LogAnalysis(
                    error_summary=parsed.get("error_summary", ""),
                    likely_cause=parsed.get("likely_cause", ""),
                    recommended_fix=parsed.get("recommended_fix", ""),
                    error_count=len(error_lines),
                )
            logger.warning(
                "Amazon Bedrock response did not contain valid JSON: %s", text[:200]
            )

        except botocore.exceptions.ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            logger.warning(
                "Amazon Bedrock API error %s for log analysis (model=%s, region=%s)",
                error_code,
                settings.bedrock_model_id,
                settings.bedrock_region,
                exc_info=True,
            )
            if error_code == "AccessDeniedException":
                hint = (
                    "Amazon Bedrock model access not enabled"
                    " — enable model access in the Amazon Bedrock console"
                )
            else:
                hint = f"Amazon Bedrock API error: {error_code}"
            return LogAnalysis(
                error_summary=f"Found {len(error_lines)} error(s) in logs",
                likely_cause=hint,
                recommended_fix=(
                    "Review the error logs manually"
                    " or check Amazon Bedrock model access permissions"
                ),
                error_count=len(error_lines),
            )
        except (json.JSONDecodeError, TypeError, KeyError) as e:
            logger.warning("Failed to parse Amazon Bedrock response for log analysis: %s", e)
        except Exception:
            logger.warning(
                "Amazon Bedrock log analysis failed (model=%s, region=%s)",
                settings.bedrock_model_id,
                settings.bedrock_region,
                exc_info=True,
            )

        return LogAnalysis(
            error_summary=f"Found {len(error_lines)} error(s) in logs",
            likely_cause="AI analysis unavailable — Amazon Bedrock invocation failed",
            recommended_fix=(
                "Check Amazon Bedrock model access and IAM permissions,"
                " or review logs manually"
            ),
            error_count=len(error_lines),
        )
