"""DR readiness collector: assess backup, replication, Multi-AZ status."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.services.cache_service import cache_get_json, cache_set_json
from src.services.dr_service import DR_CRITERIA, grade_from_score

logger = logging.getLogger(__name__)

DR_CACHE_TTL = 3900  # 65 min (must exceed 60-min collection interval)

# Resource types we assess for DR readiness
DR_RESOURCE_TYPES = set(DR_CRITERIA.keys())


class DRCollector(BaseCollector):
    """Collect DR readiness data for RDS, S3, DynamoDB, ECS resources."""

    async def run(self) -> None:
        """Run DR assessment for all accounts."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for DR collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting DR assessment for account %s", account_id)
            try:
                await self._assess_account(account_id, role_arn, external_id)
            except Exception:
                logger.error(
                    "DR assessment failed for account %s",
                    account_id,
                    exc_info=True,
                )

    async def _assess_account(
        self, account_id: str, role_arn: str, external_id: str
    ) -> None:
        """Assess DR readiness for all resources in an account."""
        all_statuses: list[dict[str, Any]] = []
        all_gaps: list[dict[str, Any]] = []
        service_scores: dict[str, list[float]] = {}
        service_counts: dict[str, dict[str, int]] = {}
        regions = self.get_regions()

        for region in regions:
            try:
                resources = await self._get_dr_resources(account_id, region)
                if not resources:
                    continue

                for resource in resources:
                    resource_id = resource.get("resource_id", "")
                    resource_type = resource.get("resource_type", "")

                    status = await self._assess_resource(
                        account_id, role_arn, external_id,
                        resource_id, resource_type, region,
                    )
                    if status is None:
                        continue

                    all_statuses.append(status)

                    # Cache individual resource status
                    await cache_set_json(
                        f"dr:resource:{account_id}:{resource_id}",
                        status,
                        ttl=DR_CACHE_TTL,
                    )

                    # Track service-level scores
                    svc = self._service_name(resource_type)
                    if svc not in service_scores:
                        service_scores[svc] = []
                        service_counts[svc] = {"protected": 0, "unprotected": 0}
                    service_scores[svc].append(status["score"])

                    if status["score"] >= 70:
                        service_counts[svc]["protected"] += 1
                    else:
                        service_counts[svc]["unprotected"] += 1

                    # Collect gaps
                    for gap_desc in status.get("gaps", []):
                        all_gaps.append({
                            "resource_id": resource_id,
                            "resource_type": resource_type,
                            "region": region,
                            "account_id": account_id,
                            "gap_type": gap_desc,
                            "recommendation": self._recommendation_for_gap(
                                resource_type, gap_desc,
                            ),
                            "grade": status["grade"],
                        })

            except Exception:
                logger.error(
                    "DR assessment failed for %s in %s",
                    account_id, region, exc_info=True,
                )

        # Build scorecard
        services = []
        all_scores: list[float] = []
        total_protected = 0
        total_unprotected = 0

        for svc_name, scores in service_scores.items():
            avg = sum(scores) / len(scores) if scores else 100.0
            grade = grade_from_score(avg)
            counts = service_counts.get(svc_name, {"protected": 0, "unprotected": 0})
            services.append({
                "service_name": svc_name,
                "resource_count": len(scores),
                "protected_count": counts["protected"],
                "unprotected_count": counts["unprotected"],
                "average_score": round(avg, 1),
                "grade": grade.value,
            })
            all_scores.extend(scores)
            total_protected += counts["protected"]
            total_unprotected += counts["unprotected"]

        overall_score = sum(all_scores) / len(all_scores) if all_scores else 100.0
        overall_grade = grade_from_score(overall_score)

        scorecard = {
            "overall_grade": overall_grade.value,
            "overall_score": round(overall_score, 1),
            "total_resources": len(all_statuses),
            "protected_count": total_protected,
            "unprotected_count": total_unprotected,
            "gap_count": len(all_gaps),
            "services": services,
            "as_of": datetime.now(tz=UTC).isoformat(),
        }

        await cache_set_json(
            f"dr:scorecard:{account_id}", scorecard, ttl=DR_CACHE_TTL,
        )
        await cache_set_json(
            f"dr:gaps:{account_id}", all_gaps, ttl=DR_CACHE_TTL,
        )

        logger.info(
            "DR assessment complete for account %s: %d resources, %d gaps, grade %s",
            account_id, len(all_statuses), len(all_gaps), overall_grade.value,
        )

    async def _get_dr_resources(
        self, account_id: str, region: str,
    ) -> list[dict[str, Any]]:
        """Get resources from cache that have DR criteria defined."""
        cached = await cache_get_json(f"resources:{account_id}:{region}")
        if not isinstance(cached, list):
            return []

        resources: list[dict[str, Any]] = []
        for item in cached:
            if not isinstance(item, dict):
                continue
            rtype = str(item.get("resource_type", ""))
            if rtype in DR_RESOURCE_TYPES:
                resources.append(item)
        return resources

    async def _assess_resource(
        self,
        account_id: str,
        role_arn: str,
        external_id: str,
        resource_id: str,
        resource_type: str,
        region: str,
    ) -> dict[str, Any] | None:
        """Assess DR readiness for a single resource."""
        try:
            if resource_type == "AWS::RDS::DBInstance":
                return await self._assess_rds(
                    account_id, role_arn, external_id, resource_id, region,
                )
            if resource_type == "AWS::S3::Bucket":
                return await self._assess_s3(
                    account_id, role_arn, external_id, resource_id, region,
                )
            if resource_type == "AWS::DynamoDB::Table":
                return await self._assess_dynamodb(
                    account_id, role_arn, external_id, resource_id, region,
                )
            if resource_type == "AWS::ECS::Service":
                return await self._assess_ecs(
                    account_id, role_arn, external_id, resource_id, region,
                )
            return None
        except Exception:
            logger.error(
                "DR assessment failed for %s (%s) in %s",
                resource_id, resource_type, region, exc_info=True,
            )
            return None

    async def _assess_rds(
        self,
        account_id: str,
        role_arn: str,
        external_id: str,
        resource_id: str,
        region: str,
    ) -> dict[str, Any]:
        """Assess RDS instance DR readiness."""
        client = await self.get_client_for_region(
            "rds", account_id, region, role_arn, external_id,
        )
        if client is None:
            return self._empty_status(resource_id, "AWS::RDS::DBInstance", region, account_id)

        try:
            response = await asyncio.to_thread(
                client.describe_db_instances,
                DBInstanceIdentifier=resource_id,
            )
            instances = response.get("DBInstances", [])
            if not instances:
                return self._empty_status(resource_id, "AWS::RDS::DBInstance", region, account_id)

            db = instances[0]
            multi_az = bool(db.get("MultiAZ", False))
            backup_enabled = int(db.get("BackupRetentionPeriod", 0)) > 0
            replicas = db.get("ReadReplicaDBInstanceIdentifiers", [])
            replication_enabled = len(replicas) > 0

        except Exception:
            logger.error("RDS describe failed for %s", resource_id, exc_info=True)
            return self._empty_status(resource_id, "AWS::RDS::DBInstance", region, account_id)

        return self._compute_status(
            resource_id, "AWS::RDS::DBInstance", region, account_id,
            backup_enabled=backup_enabled,
            replication_enabled=replication_enabled,
            multi_az=multi_az,
        )

    async def _assess_s3(
        self,
        account_id: str,
        role_arn: str,
        external_id: str,
        resource_id: str,
        region: str,
    ) -> dict[str, Any]:
        """Assess S3 bucket DR readiness."""
        client = await self.get_client_for_region(
            "s3", account_id, region, role_arn, external_id,
        )
        if client is None:
            return self._empty_status(resource_id, "AWS::S3::Bucket", region, account_id)

        backup_enabled = False
        replication_enabled = False

        try:
            versioning = await asyncio.to_thread(
                client.get_bucket_versioning, Bucket=resource_id,
            )
            backup_enabled = versioning.get("Status") == "Enabled"
        except Exception:
            logger.debug("S3 versioning check failed for %s", resource_id)

        try:
            replication = await asyncio.to_thread(
                client.get_bucket_replication, Bucket=resource_id,
            )
            rules = replication.get("ReplicationConfiguration", {}).get("Rules", [])
            replication_enabled = len(rules) > 0
        except Exception:
            # NoSuchReplicationConfiguration is expected when not configured
            pass

        return self._compute_status(
            resource_id, "AWS::S3::Bucket", region, account_id,
            backup_enabled=backup_enabled,
            replication_enabled=replication_enabled,
            multi_az=True,  # S3 is inherently multi-AZ
        )

    async def _assess_dynamodb(
        self,
        account_id: str,
        role_arn: str,
        external_id: str,
        resource_id: str,
        region: str,
    ) -> dict[str, Any]:
        """Assess DynamoDB table DR readiness."""
        client = await self.get_client_for_region(
            "dynamodb", account_id, region, role_arn, external_id,
        )
        if client is None:
            return self._empty_status(resource_id, "AWS::DynamoDB::Table", region, account_id)

        backup_enabled = False
        replication_enabled = False

        try:
            response = await asyncio.to_thread(
                client.describe_continuous_backups, TableName=resource_id,
            )
            pitr = response.get("ContinuousBackupsDescription", {})
            pitr_status = pitr.get("PointInTimeRecoveryDescription", {}).get(
                "PointInTimeRecoveryStatus", "DISABLED",
            )
            backup_enabled = pitr_status == "ENABLED"
        except Exception:
            logger.debug("DynamoDB PITR check failed for %s", resource_id)

        try:
            response = await asyncio.to_thread(
                client.describe_table, TableName=resource_id,
            )
            table = response.get("Table", {})
            replicas = table.get("Replicas", [])
            replication_enabled = len(replicas) > 0
        except Exception:
            logger.debug("DynamoDB describe failed for %s", resource_id)

        return self._compute_status(
            resource_id, "AWS::DynamoDB::Table", region, account_id,
            backup_enabled=backup_enabled,
            replication_enabled=replication_enabled,
            multi_az=True,  # DynamoDB is inherently multi-AZ
        )

    async def _assess_ecs(
        self,
        account_id: str,
        role_arn: str,
        external_id: str,
        resource_id: str,
        region: str,
    ) -> dict[str, Any]:
        """Assess ECS service DR readiness."""
        client = await self.get_client_for_region(
            "ecs", account_id, region, role_arn, external_id,
        )
        if client is None:
            return self._empty_status(resource_id, "AWS::ECS::Service", region, account_id)

        backup_enabled = False  # desiredCount >= 2
        multi_az = False

        try:
            # resource_id for ECS services is typically cluster/service ARN
            # We need to extract cluster and service names
            response = await asyncio.to_thread(
                client.describe_services,
                services=[resource_id],
                cluster=self._extract_ecs_cluster(resource_id),
            )
            services = response.get("services", [])
            if services:
                svc = services[0]
                desired = int(svc.get("desiredCount", 0))
                backup_enabled = desired >= 2

                # Check for multi-AZ via network configuration subnets
                net_config = svc.get("networkConfiguration", {}).get(
                    "awsvpcConfiguration", {},
                )
                subnets = net_config.get("subnets", [])
                multi_az = len(subnets) >= 2
        except Exception:
            logger.debug("ECS describe failed for %s", resource_id)

        return self._compute_status(
            resource_id, "AWS::ECS::Service", region, account_id,
            backup_enabled=backup_enabled,
            replication_enabled=False,  # ECS has no native replication concept
            multi_az=multi_az,
        )

    def _compute_status(
        self,
        resource_id: str,
        resource_type: str,
        region: str,
        account_id: str,
        backup_enabled: bool,
        replication_enabled: bool,
        multi_az: bool,
    ) -> dict[str, Any]:
        """Compute DR score and grade for a resource."""
        criteria = DR_CRITERIA.get(resource_type, [])
        if not criteria:
            return self._empty_status(resource_id, resource_type, region, account_id)

        checks = {
            "backup_enabled": backup_enabled,
            "replication_enabled": replication_enabled,
            "multi_az": multi_az,
        }

        criteria_met = 0
        gaps: list[str] = []

        for criterion in criteria:
            key = criterion["key"]
            if checks.get(key, False):
                criteria_met += 1
            else:
                gaps.append(criterion["label"])

        score = (criteria_met / len(criteria)) * 100 if criteria else 100.0
        grade = grade_from_score(score)

        return {
            "resource_id": resource_id,
            "resource_type": resource_type,
            "region": region,
            "account_id": account_id,
            "backup_enabled": backup_enabled,
            "replication_enabled": replication_enabled,
            "multi_az": multi_az,
            "additional_checks": {},
            "score": round(score, 1),
            "grade": grade.value,
            "gaps": gaps,
        }

    def _empty_status(
        self,
        resource_id: str,
        resource_type: str,
        region: str,
        account_id: str,
    ) -> dict[str, Any]:
        """Return a default F-grade status for unreachable resources."""
        return {
            "resource_id": resource_id,
            "resource_type": resource_type,
            "region": region,
            "account_id": account_id,
            "backup_enabled": False,
            "replication_enabled": False,
            "multi_az": False,
            "additional_checks": {},
            "score": 0.0,
            "grade": "F",
            "gaps": ["Unable to assess"],
        }

    def _service_name(self, resource_type: str) -> str:
        """Extract short service name from AWS resource type."""
        mapping = {
            "AWS::RDS::DBInstance": "RDS",
            "AWS::S3::Bucket": "S3",
            "AWS::DynamoDB::Table": "DynamoDB",
            "AWS::ECS::Service": "ECS",
        }
        return mapping.get(resource_type, resource_type)

    def _recommendation_for_gap(self, resource_type: str, gap_label: str) -> str:
        """Find recommendation text for a gap."""
        criteria = DR_CRITERIA.get(resource_type, [])
        for criterion in criteria:
            if criterion["label"] == gap_label:
                return criterion["recommendation"]
        return f"Address {gap_label} gap"

    def _extract_ecs_cluster(self, service_id: str) -> str:
        """Extract cluster name/ARN from an ECS service identifier."""
        # ECS service ARN: arn:aws:ecs:region:account:service/cluster/service-name
        if "/" in service_id:
            parts = service_id.split("/")
            if len(parts) >= 2:
                return parts[-2]
        return "default"
