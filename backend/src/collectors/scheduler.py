"""APScheduler setup: job definitions and startup/shutdown hooks."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.collectors.alarm_collector import AlarmCollector
from src.collectors.capacity_collector import CapacityCollector
from src.collectors.compliance_collector import ComplianceCollector
from src.collectors.cost_collector import CostCollector
from src.collectors.dependency_collector import DependencyCollector
from src.collectors.dr_collector import DRCollector
from src.collectors.drift_collector import DriftCollector
from src.collectors.ecs_collector import EcsCollector
from src.collectors.finops_collector import FinOpsCollector
from src.collectors.incident_collector import IncidentCollector
from src.collectors.metrics_collector import MetricsCollector
from src.collectors.network_collector import NetworkCollector
from src.collectors.resource_collector import ResourceCollector
from src.collectors.security_collector import SecurityCollector
from src.collectors.tag_collector import TagCollector
from src.config import settings

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


async def _run_resource_collection() -> None:
    """Job: collect resources from AWS Config."""
    logger.info("Scheduled resource collection starting")
    try:
        collector = ResourceCollector()
        await collector.run()
    except Exception:
        logger.error("Resource collection job failed", exc_info=True)


async def _run_alarm_collection() -> None:
    """Job: collect alarms from CloudWatch."""
    logger.info("Scheduled alarm collection starting")
    try:
        collector = AlarmCollector()
        await collector.run()
    except Exception:
        logger.error("Alarm collection job failed", exc_info=True)


async def _run_metrics_collection() -> None:
    """Job: collect metrics for alarmed resources from CloudWatch."""
    logger.info("Scheduled metrics collection starting")
    try:
        collector = MetricsCollector()
        await collector.run()
    except Exception:
        logger.error("Metrics collection job failed", exc_info=True)


async def _run_cost_collection() -> None:
    """Job: collect cost data from Cost Explorer."""
    logger.info("Scheduled cost collection starting")
    try:
        collector = CostCollector()
        await collector.run()
    except Exception:
        logger.error("Cost collection job failed", exc_info=True)


async def _run_dependency_collection() -> None:
    """Job: collect resource dependencies from AWS Config."""
    logger.info("Scheduled dependency collection starting")
    try:
        collector = DependencyCollector()
        await collector.run()
    except Exception:
        logger.error("Dependency collection job failed", exc_info=True)


async def _run_security_collection() -> None:
    """Job: collect security findings from Security Hub + GuardDuty."""
    logger.info("Scheduled security collection starting")
    try:
        collector = SecurityCollector()
        await collector.run()
    except Exception:
        logger.error("Security collection job failed", exc_info=True)


async def _run_tag_collection() -> None:
    """Job: collect tag compliance data."""
    logger.info("Scheduled tag collection starting")
    try:
        collector = TagCollector()
        await collector.run()
    except Exception:
        logger.error("Tag collection job failed", exc_info=True)


async def _run_compliance_collection() -> None:
    """Job: evaluate compliance rules against cached resources."""
    logger.info("Scheduled compliance collection starting")
    try:
        collector = ComplianceCollector()
        await collector.run()
    except Exception:
        logger.error("Compliance collection job failed", exc_info=True)


async def _run_incident_collection() -> None:
    """Job: scan cached alarms for correlated anomalies and create incidents."""
    logger.info("Scheduled incident collection starting")
    try:
        collector = IncidentCollector()
        await collector.run()
    except Exception:
        logger.error("Incident collection job failed", exc_info=True)


async def _run_drift_collection() -> None:
    """Job: collect CloudFormation drift data."""
    logger.info("Scheduled drift collection starting")
    try:
        collector = DriftCollector()
        await collector.run()
    except Exception:
        logger.error("Drift collection job failed", exc_info=True)


async def _run_ecs_collection() -> None:
    """Job: collect ECS cluster, service, task, and container data."""
    logger.info("Scheduled ECS collection starting")
    try:
        collector = EcsCollector()
        await collector.run()
    except Exception:
        logger.error("ECS collection job failed", exc_info=True)


async def _run_network_collection() -> None:
    """Job: collect VPC network topology data."""
    logger.info("Scheduled network topology collection starting")
    try:
        collector = NetworkCollector()
        await collector.run()
    except Exception:
        logger.error("Network topology collection job failed", exc_info=True)


async def _run_capacity_collection() -> None:
    """Job: compute capacity forecasts from CloudWatch metric history."""
    logger.info("Scheduled capacity collection starting")
    try:
        collector = CapacityCollector()
        await collector.run()
    except Exception:
        logger.error("Capacity collection job failed", exc_info=True)


async def _run_dr_collection() -> None:
    """Job: assess DR readiness for RDS, S3, DynamoDB, ECS resources."""
    logger.info("Scheduled DR readiness collection starting")
    try:
        collector = DRCollector()
        await collector.run()
    except Exception:
        logger.error("DR readiness collection job failed", exc_info=True)


async def _run_finops_collection() -> None:
    """Job: collect FinOps recommendations from AWS optimization APIs."""
    logger.info("Scheduled FinOps collection starting")
    try:
        collector = FinOpsCollector()
        await collector.run()
    except Exception:
        logger.error("FinOps collection job failed", exc_info=True)


def start_scheduler() -> None:
    """Start the APScheduler with all collection jobs."""
    global _scheduler  # noqa: PLW0603

    if not settings.scheduler_enabled:
        logger.info("Scheduler disabled by configuration")
        return

    _scheduler = AsyncIOScheduler()

    # Resource collection every 5 minutes, max_instances=1 to prevent overlap (N1)
    _scheduler.add_job(
        _run_resource_collection,
        "interval",
        minutes=5,
        id="resource_collection",
        max_instances=1,
        name="Resource Collection (AWS Config)",
    )

    # Alarm collection every 1 minute, max_instances=1 to prevent overlap (N1)
    _scheduler.add_job(
        _run_alarm_collection,
        "interval",
        minutes=1,
        id="alarm_collection",
        max_instances=1,
        name="Alarm Collection (CloudWatch)",
    )

    # Metrics collection every 5 minutes for resources with active alarms
    _scheduler.add_job(
        _run_metrics_collection,
        "interval",
        minutes=5,
        id="metrics_collection",
        max_instances=1,
        name="Metrics Collection (CloudWatch)",
    )

    # Cost collection every 30 minutes (L11: data delayed 24h, $0.01/call)
    _scheduler.add_job(
        _run_cost_collection,
        "interval",
        minutes=30,
        id="cost_collection",
        max_instances=1,
        name="Cost Collection (Cost Explorer)",
        next_run_time=datetime.now(UTC),
    )

    # Dependency collection every 10 minutes
    _scheduler.add_job(
        _run_dependency_collection,
        "interval",
        minutes=10,
        id="dependency_collection",
        max_instances=1,
        name="Dependency Collection (AWS Config)",
    )

    # Security collection every 60 minutes (L11: cache 10 min, 3 TPS limit)
    _scheduler.add_job(
        _run_security_collection,
        "interval",
        minutes=60,
        id="security_collection",
        max_instances=1,
        name="Security Collection (Security Hub + GuardDuty)",
        next_run_time=datetime.now(UTC),
    )

    # Tag compliance collection every 60 minutes
    _scheduler.add_job(
        _run_tag_collection,
        "interval",
        minutes=60,
        id="tag_collection",
        max_instances=1,
        name="Tag Compliance Collection (Resource Groups Tagging)",
        next_run_time=datetime.now(UTC),
    )

    # Compliance evaluation at config interval (default 60 min)
    _scheduler.add_job(
        _run_compliance_collection,
        "interval",
        minutes=settings.compliance_collection_interval,
        id="compliance_collection",
        max_instances=1,
        name="Compliance Collection (Rule Engine Evaluation)",
        next_run_time=datetime.now(UTC),
    )

    # Incident collection at config interval (default 2 min)
    _scheduler.add_job(
        _run_incident_collection,
        "interval",
        minutes=settings.incident_collection_interval,
        id="incident_collection",
        max_instances=1,
        name="Incident Collection (Alarm Correlation)",
    )

    # Drift collection at config interval (default 60 min)
    _scheduler.add_job(
        _run_drift_collection,
        "interval",
        minutes=settings.drift_collection_interval,
        id="drift_collection",
        max_instances=1,
        name="Drift Collection (CloudFormation Drift Detection)",
        next_run_time=datetime.now(UTC),
    )

    # FinOps collection at config interval (default 60 min)
    _scheduler.add_job(
        _run_finops_collection,
        "interval",
        minutes=settings.finops_collection_interval,
        id="finops_collection",
        max_instances=1,
        name="FinOps Collection (Compute Optimizer + Trusted Advisor + Cost Explorer)",
        next_run_time=datetime.now(UTC),
    )

    # Network topology collection at config interval (default 5 min)
    _scheduler.add_job(
        _run_network_collection,
        "interval",
        minutes=settings.network_collection_interval,
        id="network_collection",
        max_instances=1,
        name="Network Topology Collection (VPCs, Subnets, Gateways, SGs)",
    )

    # ECS collection at config interval (default 5 min)
    _scheduler.add_job(
        _run_ecs_collection,
        "interval",
        minutes=settings.ecs_collection_interval,
        id="ecs_collection",
        max_instances=1,
        name="ECS Collection (Clusters, Services, Tasks)",
    )

    # Capacity forecast collection at config interval (default 30 min)
    _scheduler.add_job(
        _run_capacity_collection,
        "interval",
        minutes=settings.capacity_collection_interval,
        id="capacity_collection",
        max_instances=1,
        name="Capacity Collection (CloudWatch Forecasting)",
        next_run_time=datetime.now(UTC),
    )

    # DR readiness collection at config interval (default 60 min)
    _scheduler.add_job(
        _run_dr_collection,
        "interval",
        minutes=settings.dr_collection_interval,
        id="dr_collection",
        max_instances=1,
        name="DR Readiness Collection (Backup/Replication/Multi-AZ Assessment)",
        next_run_time=datetime.now(UTC),
    )

    _scheduler.start()
    logger.info(
        "Scheduler started with resource (5min), alarm (1min), "
        "metrics (5min), cost (30min), dependency (10min), "
        "security (60min), tag (60min), compliance (%dmin), "
        "incident (%dmin), drift (%dmin), finops (%dmin), "
        "network (%dmin), ecs (%dmin), capacity (%dmin), dr (%dmin) jobs",
        settings.compliance_collection_interval,
        settings.incident_collection_interval,
        settings.drift_collection_interval,
        settings.finops_collection_interval,
        settings.network_collection_interval,
        settings.ecs_collection_interval,
        settings.capacity_collection_interval,
        settings.dr_collection_interval,
    )


def stop_scheduler() -> None:
    """Stop the scheduler gracefully."""
    global _scheduler  # noqa: PLW0603
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("Scheduler stopped")
