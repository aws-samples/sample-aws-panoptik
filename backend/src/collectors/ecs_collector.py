"""ECS collector: enumerates clusters, services, tasks, containers."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.config import settings
from src.models.container import (
    DeploymentEvent,
    EcsClusterSummary,
    EcsContainerDetail,
    EcsServiceDetail,
    EcsTaskDetail,
)
from src.services.cache_service import cache_get_json, cache_set_json

logger = logging.getLogger(__name__)

ECS_CACHE_TTL = settings.ecs_collection_interval * 60 + 300  # +5min buffer
TASK_DEF_CACHE_TTL = 86400  # 24 hours (task defs are immutable)
DESCRIBE_CLUSTERS_BATCH = 10
DESCRIBE_SERVICES_BATCH = 10
DESCRIBE_TASKS_BATCH = 100


class EcsCollector(BaseCollector):
    """Collect ECS cluster, service, task, and container data."""

    async def run(self) -> None:
        """Iterate accounts and regions, collecting ECS data."""
        accounts = self.get_accounts()
        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            await self.collect_all_regions(
                service="ecs",
                account_id=account_id,
                role_arn=role_arn,
                external_id=external_id,
                collect_fn=self._collect_region,
            )

    async def _collect_region(
        self, client: Any, region: str, account_id: str
    ) -> None:
        """Collect all ECS clusters in a single region."""
        cluster_arns = await self.paginate_sync_call(
            client,
            "list_clusters",
            result_key="clusterArns",
            token_key="nextToken",
            token_param="nextToken",
        )

        if not cluster_arns:
            return

        # DescribeClusters in batches of 10
        all_clusters: list[dict[str, Any]] = []
        for i in range(0, len(cluster_arns), DESCRIBE_CLUSTERS_BATCH):
            batch = cluster_arns[i : i + DESCRIBE_CLUSTERS_BATCH]
            response = await asyncio.to_thread(
                client.describe_clusters, clusters=batch
            )
            all_clusters.extend(response.get("clusters", []))

        cluster_summaries: list[dict[str, Any]] = []
        for raw_cluster in all_clusters:
            cluster_arn = raw_cluster.get("clusterArn", "")
            cluster_name = raw_cluster.get("clusterName", "")

            summary = EcsClusterSummary(
                cluster_arn=cluster_arn,
                cluster_name=cluster_name,
                region=region,
                account_id=account_id,
                status=raw_cluster.get("status", ""),
                active_services_count=raw_cluster.get("activeServicesCount", 0),
                running_tasks_count=raw_cluster.get("runningTasksCount", 0),
                pending_tasks_count=raw_cluster.get("pendingTasksCount", 0),
                registered_container_instances_count=raw_cluster.get(
                    "registeredContainerInstancesCount", 0
                ),
            )
            cluster_summaries.append(summary.model_dump())

            # Collect services for this cluster
            await self._collect_cluster_services(
                client, cluster_arn, cluster_name, region, account_id
            )

        # Cache cluster list per account+region
        cache_key = f"ecs:clusters:{account_id}:{region}"
        await cache_set_json(cache_key, cluster_summaries, ttl=ECS_CACHE_TTL)
        logger.info(
            "Cached %d ECS clusters for %s/%s",
            len(cluster_summaries),
            account_id,
            region,
        )

    async def _collect_cluster_services(
        self,
        client: Any,
        cluster_arn: str,
        cluster_name: str,
        region: str,
        account_id: str,
    ) -> None:
        """Collect services and tasks for a cluster."""
        service_arns = await self.paginate_sync_call(
            client,
            "list_services",
            result_key="serviceArns",
            token_key="nextToken",
            token_param="nextToken",
            cluster=cluster_arn,
        )

        if not service_arns:
            await cache_set_json(
                f"ecs:cluster:{cluster_arn}:services", [], ttl=ECS_CACHE_TTL
            )
            return

        # DescribeServices in batches of 10
        all_services: list[dict[str, Any]] = []
        for i in range(0, len(service_arns), DESCRIBE_SERVICES_BATCH):
            batch = service_arns[i : i + DESCRIBE_SERVICES_BATCH]
            response = await asyncio.to_thread(
                client.describe_services, cluster=cluster_arn, services=batch
            )
            all_services.extend(response.get("services", []))

        service_details: list[dict[str, Any]] = []
        for raw_svc in all_services:
            service_arn = raw_svc.get("serviceArn", "")
            service_name = raw_svc.get("serviceName", "")

            deployments = [
                DeploymentEvent(
                    id=d.get("id", ""),
                    status=d.get("status", ""),
                    task_definition=d.get("taskDefinition", ""),
                    desired_count=d.get("desiredCount", 0),
                    running_count=d.get("runningCount", 0),
                    pending_count=d.get("pendingCount", 0),
                    created_at=str(d.get("createdAt", "")),
                    updated_at=str(d.get("updatedAt", "")),
                    rollout_state=d.get("rolloutState", ""),
                ).model_dump()
                for d in raw_svc.get("deployments", [])
            ]

            svc_detail = EcsServiceDetail(
                service_arn=service_arn,
                service_name=service_name,
                cluster_arn=cluster_arn,
                cluster_name=cluster_name,
                status=raw_svc.get("status", ""),
                launch_type=raw_svc.get("launchType", ""),
                task_definition=raw_svc.get("taskDefinition", ""),
                desired_count=raw_svc.get("desiredCount", 0),
                running_count=raw_svc.get("runningCount", 0),
                pending_count=raw_svc.get("pendingCount", 0),
                deployments=deployments,
                load_balancers=raw_svc.get("loadBalancers", []),
                health_check_grace_period=raw_svc.get(
                    "healthCheckGracePeriodSeconds"
                ),
            )
            service_details.append(svc_detail.model_dump())

            # Cache individual service
            await cache_set_json(
                f"ecs:service:{service_arn}",
                svc_detail.model_dump(),
                ttl=ECS_CACHE_TTL,
            )

            # Collect tasks for this service
            await self._collect_service_tasks(
                client, cluster_arn, service_name, service_arn
            )

        # Cache services list for cluster
        await cache_set_json(
            f"ecs:cluster:{cluster_arn}:services",
            service_details,
            ttl=ECS_CACHE_TTL,
        )

    async def _collect_service_tasks(
        self,
        client: Any,
        cluster_arn: str,
        service_name: str,
        service_arn: str,
    ) -> None:
        """Collect tasks for a service."""
        task_arns = await self.paginate_sync_call(
            client,
            "list_tasks",
            result_key="taskArns",
            token_key="nextToken",
            token_param="nextToken",
            cluster=cluster_arn,
            serviceName=service_name,
        )

        if not task_arns:
            await cache_set_json(
                f"ecs:tasks:{service_arn}", [], ttl=ECS_CACHE_TTL
            )
            return

        # DescribeTasks in batches of 100
        all_tasks: list[dict[str, Any]] = []
        for i in range(0, len(task_arns), DESCRIBE_TASKS_BATCH):
            batch = task_arns[i : i + DESCRIBE_TASKS_BATCH]
            response = await asyncio.to_thread(
                client.describe_tasks, cluster=cluster_arn, tasks=batch
            )
            all_tasks.extend(response.get("tasks", []))

        task_details: list[dict[str, Any]] = []
        for raw_task in all_tasks:
            task_def_arn = raw_task.get("taskDefinitionArn", "")
            task_def = await self._get_task_definition(client, task_def_arn)

            containers = self._parse_containers(raw_task, task_def)

            task_detail = EcsTaskDetail(
                task_arn=raw_task.get("taskArn", ""),
                task_definition_arn=task_def_arn,
                cluster_arn=cluster_arn,
                service_name=service_name,
                status=raw_task.get("lastStatus", ""),
                launch_type=raw_task.get("launchType", ""),
                started_at=str(raw_task.get("startedAt", "")),
                stopped_at=str(raw_task.get("stoppedAt", "")),
                stop_code=raw_task.get("stopCode", ""),
                stopped_reason=raw_task.get("stoppedReason", ""),
                containers=containers,
                cpu=raw_task.get("cpu", ""),
                memory=raw_task.get("memory", ""),
                health_status=raw_task.get("healthStatus", ""),
            )
            task_details.append(task_detail.model_dump())

        await cache_set_json(
            f"ecs:tasks:{service_arn}", task_details, ttl=ECS_CACHE_TTL
        )

    def _parse_containers(
        self, raw_task: dict[str, Any], task_def: dict[str, Any] | None
    ) -> list[EcsContainerDetail]:
        """Parse container info from task + task definition."""
        containers: list[EcsContainerDetail] = []
        task_containers = raw_task.get("containers", [])
        # Build container def lookup from task definition
        container_defs: dict[str, dict[str, Any]] = {}
        if task_def:
            for cd in task_def.get("containerDefinitions", []):
                container_defs[cd.get("name", "")] = cd

        for c in task_containers:
            name = c.get("name", "")
            cd = container_defs.get(name, {})

            # Extract log configuration
            log_group = ""
            log_stream = ""
            log_region = ""
            log_config = cd.get("logConfiguration", {})
            if log_config.get("logDriver") == "awslogs":
                log_opts = log_config.get("options", {})
                log_group = log_opts.get("awslogs-group", "")
                log_stream = log_opts.get("awslogs-stream-prefix", "")
                log_region = log_opts.get("awslogs-region", "")

            containers.append(
                EcsContainerDetail(
                    container_arn=c.get("containerArn", ""),
                    name=name,
                    image=c.get("image", cd.get("image", "")),
                    status=c.get("lastStatus", ""),
                    exit_code=c.get("exitCode"),
                    reason=c.get("reason", ""),
                    cpu=cd.get("cpu", 0),
                    memory=cd.get("memory", 0),
                    network_bindings=c.get("networkBindings", []),
                    log_group=log_group,
                    log_stream=log_stream,
                    log_region=log_region,
                )
            )
        return containers

    async def _get_task_definition(
        self, client: Any, task_def_arn: str
    ) -> dict[str, Any] | None:
        """Get task definition, cached in Redis (immutable)."""
        if not task_def_arn:
            return None

        cache_key = f"ecs:taskdef:{task_def_arn}"
        cached = await cache_get_json(cache_key)
        if cached and isinstance(cached, dict):
            return cached

        try:
            response = await asyncio.to_thread(
                client.describe_task_definition, taskDefinition=task_def_arn
            )
            task_def: dict[str, Any] = response.get("taskDefinition", {})
            await cache_set_json(cache_key, task_def, ttl=TASK_DEF_CACHE_TTL)
            return task_def
        except Exception:
            logger.warning(
                "Failed to describe task definition %s", task_def_arn, exc_info=True
            )
            return None
