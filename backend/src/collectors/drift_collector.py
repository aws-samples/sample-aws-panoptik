"""Drift collector: CloudFormation drift detection via background scan."""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from datetime import UTC, datetime
from typing import Any

from botocore.exceptions import ClientError

from src.collectors.base_collector import _OPT_IN_ERRORS, BaseCollector
from src.config import settings
from src.models.drift import (
    DriftScanStatus,
    DriftSummary,
    PropertyDifference,
    ResourceDrift,
    StackDriftSummary,
)
from src.services.cache_service import cache_set_json

logger = logging.getLogger(__name__)

# CloudFormation API rate limit: 1 TPS for DetectStackDrift
_DETECT_DRIFT_DELAY = 1.5
# Max time to wait for drift detection per stack
_DRIFT_TIMEOUT_SECONDS = 300  # 5 minutes
# Polling interval for drift detection status
_POLL_INTERVAL_SECONDS = 5

# Resource types classified as HIGH severity when drifted
_HIGH_SEVERITY_TYPES = {
    "AWS::IAM::Role",
    "AWS::IAM::Policy",
    "AWS::IAM::User",
    "AWS::IAM::Group",
    "AWS::IAM::ManagedPolicy",
    "AWS::IAM::InstanceProfile",
    "AWS::EC2::SecurityGroup",
    "AWS::EC2::NetworkAcl",
    "AWS::KMS::Key",
    "AWS::S3::BucketPolicy",
    "AWS::SQS::QueuePolicy",
    "AWS::SNS::TopicPolicy",
    "AWS::Lambda::Permission",
}

# Resource types classified as MEDIUM severity
_MEDIUM_SEVERITY_TYPES = {
    "AWS::EC2::Instance",
    "AWS::RDS::DBInstance",
    "AWS::Lambda::Function",
    "AWS::ECS::Service",
    "AWS::ECS::TaskDefinition",
    "AWS::ElasticLoadBalancingV2::LoadBalancer",
    "AWS::AutoScaling::AutoScalingGroup",
    "AWS::DynamoDB::Table",
    "AWS::SQS::Queue",
    "AWS::SNS::Topic",
}

# Throttle error codes that warrant retry with backoff
_THROTTLE_ERRORS = ("Throttling", "ThrottlingException", "RequestLimitExceeded")


def _classify_severity(resource_type: str) -> str:
    """Classify drift severity based on resource type."""
    if resource_type in _HIGH_SEVERITY_TYPES:
        return "HIGH"
    if resource_type in _MEDIUM_SEVERITY_TYPES:
        return "MEDIUM"
    return "LOW"


def _cache_ttl() -> int:
    """Return cache TTL in seconds based on collection interval."""
    return settings.drift_collection_interval * 60 + 300  # +5min buffer


class DriftCollector(BaseCollector):
    """Collects CloudFormation drift data across accounts and regions."""

    async def run(self, scan_id: str | None = None) -> None:
        """Run drift detection for all accounts and regions."""
        if scan_id is None:
            scan_id = str(uuid.uuid4())

        accounts = self.get_accounts()
        regions = self.get_regions()

        total_stacks_count = 0
        scanned_stacks_count = 0
        all_stack_summaries: list[dict[str, object]] = []
        now_iso = datetime.now(UTC).isoformat()

        # Update scan status
        scan_status = DriftScanStatus(
            scan_id=scan_id,
            status="IN_PROGRESS",
            stacks_scanned=0,
            stacks_total=0,
            started_at=now_iso,
        )
        await cache_set_json(
            f"drift:scan:{scan_id}", scan_status.model_dump(), ttl=_cache_ttl()
        )

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            for region in regions:
                try:
                    client = await self.get_client_for_region(
                        "cloudformation", account_id, region, role_arn, external_id
                    )
                    if client is None:
                        continue

                    stacks = await self._list_stacks(client)
                    total_stacks_count += len(stacks)

                    # Update scan status with total
                    scan_status.stacks_total = total_stacks_count
                    await cache_set_json(
                        f"drift:scan:{scan_id}",
                        scan_status.model_dump(),
                        ttl=_cache_ttl(),
                    )

                    for stack in stacks:
                        stack_name = str(stack.get("StackName", ""))
                        stack_id = str(stack.get("StackId", ""))

                        try:
                            drift_status = await self._detect_stack_drift(
                                client, stack_name
                            )
                            resources = await self._get_resource_drifts(
                                client, stack_name, stack_id, account_id, region
                            )

                            drifted_count = sum(
                                1
                                for r in resources
                                if r.drift_status in ("MODIFIED", "DELETED")
                            )
                            total_res = len(resources)

                            summary = StackDriftSummary(
                                stack_id=stack_id,
                                stack_name=stack_name,
                                region=region,
                                account_id=account_id,
                                total_resources=total_res,
                                drifted_resources=drifted_count,
                                drift_status="DRIFTED"
                                if drifted_count > 0
                                else drift_status,
                                last_scanned=now_iso,
                            )
                            all_stack_summaries.append(summary.model_dump())

                            # Cache per-stack resources
                            await cache_set_json(
                                f"drift:resources:{stack_id}",
                                [r.model_dump() for r in resources],
                                ttl=_cache_ttl(),
                            )

                        except Exception:
                            logger.error(
                                "Drift detection failed for stack %s in %s/%s",
                                stack_name,
                                account_id,
                                region,
                                exc_info=True,
                            )
                            # Still record the stack with NOT_CHECKED status
                            all_stack_summaries.append(
                                StackDriftSummary(
                                    stack_id=stack_id,
                                    stack_name=stack_name,
                                    region=region,
                                    account_id=account_id,
                                    drift_status="NOT_CHECKED",
                                    last_scanned=now_iso,
                                ).model_dump()
                            )

                        scanned_stacks_count += 1
                        scan_status.stacks_scanned = scanned_stacks_count
                        await cache_set_json(
                            f"drift:scan:{scan_id}",
                            scan_status.model_dump(),
                            ttl=_cache_ttl(),
                        )

                        # Rate limit: 1 TPS for DetectStackDrift
                        await asyncio.sleep(_DETECT_DRIFT_DELAY)

                except ClientError as e:
                    error_code = e.response.get("Error", {}).get("Code", "")
                    if error_code in _OPT_IN_ERRORS:
                        logger.warning(
                            "Skipping opt-in region %s for account %s: %s",
                            region,
                            account_id,
                            error_code,
                        )
                    else:
                        logger.error(
                            "Drift collection failed for %s/%s: %s",
                            account_id,
                            region,
                            error_code,
                            exc_info=True,
                        )
                except Exception:
                    logger.error(
                        "Drift collection failed for %s/%s",
                        account_id,
                        region,
                        exc_info=True,
                    )

        # Cache all stack summaries
        await cache_set_json(
            "drift:stacks", all_stack_summaries, ttl=_cache_ttl()
        )

        # Compute and cache summary
        stacks_with_drift = sum(
            1
            for s in all_stack_summaries
            if s.get("drift_status") == "DRIFTED"
        )
        total_drifted = sum(
            int(s.get("drifted_resources", 0))  # type: ignore[call-overload]
            for s in all_stack_summaries
        )
        total_stacks = len(all_stack_summaries)
        drift_pct = (
            (stacks_with_drift / total_stacks * 100) if total_stacks > 0 else 0.0
        )

        drift_summary = DriftSummary(
            total_stacks=total_stacks,
            stacks_with_drift=stacks_with_drift,
            total_drifted_resources=total_drifted,
            drift_percentage=round(drift_pct, 1),
            last_scan_time=now_iso,
        )
        await cache_set_json(
            "drift:summary", drift_summary.model_dump(), ttl=_cache_ttl()
        )

        # Mark scan as completed
        scan_status.status = "COMPLETED"
        scan_status.stacks_scanned = scanned_stacks_count
        scan_status.stacks_total = total_stacks_count
        await cache_set_json(
            f"drift:scan:{scan_id}", scan_status.model_dump(), ttl=_cache_ttl()
        )

        logger.info(
            "Drift collection complete: %d stacks, %d drifted, %.1f%%",
            total_stacks,
            stacks_with_drift,
            drift_pct,
        )

    async def _list_stacks(self, client: Any) -> list[dict[str, object]]:
        """List active CloudFormation stacks."""
        return await self.paginate_sync_call(
            client,
            "list_stacks",
            "StackSummaries",
            StackStatusFilter=[
                "CREATE_COMPLETE",
                "UPDATE_COMPLETE",
                "UPDATE_ROLLBACK_COMPLETE",
                "IMPORT_COMPLETE",
                "IMPORT_ROLLBACK_COMPLETE",
            ],
        )

    async def _detect_stack_drift(
        self, client: Any, stack_name: str
    ) -> str:
        """Trigger drift detection and poll until complete or timeout."""
        detection_id = ""
        for attempt in range(3):
            try:
                response = await asyncio.to_thread(
                    client.detect_stack_drift,
                    StackName=stack_name,
                )
                detection_id = response.get("StackDriftDetectionId", "")
                break
            except ClientError as exc:
                error_code = exc.response.get("Error", {}).get("Code", "")
                if error_code in _THROTTLE_ERRORS and attempt < 2:
                    await asyncio.sleep(2 ** (attempt + 1))  # 2, 4, 8
                    continue
                logger.warning(
                    "DetectStackDrift API error for %s: %s",
                    stack_name,
                    error_code,
                )
                return "NOT_CHECKED"
            except Exception:
                logger.warning(
                    "DetectStackDrift unexpected error for %s",
                    stack_name,
                    exc_info=True,
                )
                return "NOT_CHECKED"
        else:
            logger.warning("DetectStackDrift throttled after 3 retries for %s", stack_name)
            return "NOT_CHECKED"

        start = time.monotonic()
        while time.monotonic() - start < _DRIFT_TIMEOUT_SECONDS:
            try:
                status_response = await asyncio.to_thread(
                    client.describe_stack_drift_detection_status,
                    StackDriftDetectionId=detection_id,
                )
            except Exception:
                logger.warning(
                    "DescribeStackDriftDetectionStatus error for %s",
                    stack_name,
                    exc_info=True,
                )
                return "NOT_CHECKED"

            detection_status = status_response.get("DetectionStatus", "")

            if detection_status == "DETECTION_COMPLETE":
                return str(
                    status_response.get("StackDriftStatus", "NOT_CHECKED")
                )
            if detection_status == "DETECTION_FAILED":
                logger.warning(
                    "Drift detection failed for %s: %s",
                    stack_name,
                    status_response.get("DetectionStatusReason", "unknown"),
                )
                return "NOT_CHECKED"

            await asyncio.sleep(_POLL_INTERVAL_SECONDS)

        logger.warning("Drift detection timed out for stack %s", stack_name)
        return "NOT_CHECKED"

    async def _get_resource_drifts(
        self,
        client: Any,
        stack_name: str,
        stack_id: str,
        account_id: str,
        region: str,
    ) -> list[ResourceDrift]:
        """Fetch resource drifts for a stack."""
        raw_drifts = await self.paginate_sync_call(
            client,
            "describe_stack_resource_drifts",
            "StackResourceDrifts",
            StackName=stack_name,
            StackResourceDriftStatusFilters=[
                "IN_SYNC",
                "MODIFIED",
                "DELETED",
                "NOT_CHECKED",
            ],
        )

        resources: list[ResourceDrift] = []
        now_iso = datetime.now(UTC).isoformat()

        for drift in raw_drifts:
            resource_type = str(drift.get("ResourceType", ""))
            logical_id = str(drift.get("LogicalResourceId", ""))
            physical_id = str(drift.get("PhysicalResourceId", ""))
            drift_status = str(drift.get("StackResourceDriftStatus", "NOT_CHECKED"))

            # Parse properties
            expected_raw = drift.get("ExpectedProperties", "{}")
            actual_raw = drift.get("ActualProperties", "{}")
            try:
                expected = (
                    json.loads(expected_raw) if isinstance(expected_raw, str) else expected_raw
                )
            except (json.JSONDecodeError, TypeError):
                expected = {}
            try:
                actual = json.loads(actual_raw) if isinstance(actual_raw, str) else actual_raw
            except (json.JSONDecodeError, TypeError):
                actual = {}

            # Parse property differences
            prop_diffs: list[PropertyDifference] = []
            for pd in drift.get("PropertyDifferences", []):
                prop_diffs.append(
                    PropertyDifference(
                        path=str(pd.get("PropertyPath", "")),
                        expected=str(pd.get("ExpectedValue", "")),
                        actual=str(pd.get("ActualValue", "")),
                        change_type=pd.get("DifferenceType", "NOT_EQUAL"),
                    )
                )

            resource_id = f"{stack_id}:{logical_id}"

            resources.append(
                ResourceDrift(
                    resource_id=resource_id,
                    logical_id=logical_id,
                    physical_id=physical_id,
                    resource_type=resource_type,
                    stack_id=stack_id,
                    stack_name=stack_name,
                    drift_status=drift_status,
                    expected_properties=expected if isinstance(expected, dict) else {},
                    actual_properties=actual if isinstance(actual, dict) else {},
                    property_differences=prop_diffs,
                    severity=_classify_severity(resource_type),
                    detected_at=now_iso,
                )
            )

        return resources
