"""FinOps collector: Compute Optimizer, Trusted Advisor, Cost Explorer RI/SP."""

from __future__ import annotations

import asyncio
import hashlib
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.services.cache_service import cache_get_json, cache_set_json

logger = logging.getLogger(__name__)

FINOPS_CACHE_TTL = 3900  # 65 min (must exceed 60-min collection interval)

# Risk weights for scoring
_RISK_WEIGHT: dict[str, int] = {"low": 1, "medium": 2, "high": 3}


def _make_id(source: str, resource_id: str, rec_type: str) -> str:
    """Generate a deterministic recommendation ID."""
    raw = f"{source}:{resource_id}:{rec_type}"
    return f"rec-{hashlib.sha256(raw.encode()).hexdigest()[:12]}"


def _score(savings: float, risk: str) -> float:
    """Score a recommendation: savings / risk_weight."""
    weight = _RISK_WEIGHT.get(risk, 1)
    return savings / weight if weight > 0 else savings


class FinOpsCollector(BaseCollector):
    """Collect FinOps recommendations from multiple AWS sources."""

    async def run(self) -> None:
        """Run FinOps collection across all accounts."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for FinOps collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting FinOps collection for account %s", account_id)
            try:
                await self._collect_for_account(account_id, role_arn, external_id)
            except Exception:
                logger.error(
                    "FinOps collection failed for account %s", account_id, exc_info=True
                )

    async def _collect_for_account(
        self, account_id: str, role_arn: str, external_id: str
    ) -> None:
        """Collect from all sources for a single account."""
        all_recs: list[dict[str, Any]] = []

        # 1. Compute Optimizer (global service, us-east-1)
        co_recs = await self._collect_compute_optimizer(
            account_id, role_arn, external_id
        )
        all_recs.extend(co_recs)

        # 2. Trusted Advisor (global service, us-east-1)
        ta_recs = await self._collect_trusted_advisor(
            account_id, role_arn, external_id
        )
        all_recs.extend(ta_recs)

        # 3. Cost Explorer RI/SP coverage
        ce_recs = await self._collect_ri_sp_coverage(
            account_id, role_arn, external_id
        )
        all_recs.extend(ce_recs)

        # Deduplicate: same resource + same type, keep highest-scoring
        deduped = self._deduplicate(all_recs)

        # Don't overwrite good cache with empty results (transient API failures)
        if not deduped:
            existing = await cache_get_json(f"finops:recommendations:{account_id}")
            if existing:
                logger.warning(
                    "FinOps collection returned 0 results for account %s but cache has %d — preserving cache",
                    account_id, len(existing),
                )
                return

        # Cache
        await cache_set_json(
            f"finops:recommendations:{account_id}",
            deduped,
            ttl=FINOPS_CACHE_TTL,
        )

        logger.info(
            "FinOps collection complete for account %s: %d recommendations",
            account_id, len(deduped),
        )

    async def _collect_compute_optimizer(
        self, account_id: str, role_arn: str, external_id: str
    ) -> list[dict[str, Any]]:
        """Collect EC2 and ASG recommendations from Compute Optimizer."""
        recs: list[dict[str, Any]] = []

        try:
            client = await self.get_client_for_region(
                "compute-optimizer", account_id, "us-east-1", role_arn, external_id
            )
            if client is None:
                return recs

            # Check enrollment
            status_resp = await asyncio.to_thread(client.get_enrollment_status)
            if status_resp.get("status") != "Active":
                logger.info(
                    "Compute Optimizer not enrolled for account %s (status=%s)",
                    account_id, status_resp.get("status"),
                )
                return recs

            # EC2 instance recommendations (paginated)
            ec2_recs = await self.paginate_sync_call(
                client,
                "get_ec2_instance_recommendations",
                result_key="instanceRecommendations",
                token_key="nextToken",
                token_param="nextToken",
            )

            for inst in ec2_recs:
                instance_arn = inst.get("instanceArn", "")
                fallback_id = instance_arn.split("/")[-1] if "/" in instance_arn else instance_arn
                instance_id = inst.get("instanceName", fallback_id)
                finding = inst.get("finding", "")

                if finding not in ("OVER_PROVISIONED", "UNDER_PROVISIONED"):
                    continue

                current_type = inst.get("currentInstanceType", "")
                options = inst.get("recommendationOptions", [])
                if not options:
                    continue

                best = options[0]
                rec_type = best.get("instanceType", "")
                perf_risk = float(best.get("performanceRisk", 0))

                # Estimate savings from projected utilization metrics
                current_price = self._estimate_monthly_price(current_type)
                rec_price = self._estimate_monthly_price(rec_type)
                savings = max(0.0, current_price - rec_price)

                risk = "low" if perf_risk < 2 else "medium" if perf_risk < 4 else "high"

                recs.append({
                    "id": _make_id("compute-optimizer", instance_id, "right-sizing"),
                    "type": "right-sizing",
                    "resource_id": instance_id,
                    "resource_arn": instance_arn,
                    "resource_type": "EC2 Instance",
                    "region": self._region_from_arn(instance_arn),
                    "current_cost": round(current_price, 2),
                    "estimated_savings": round(savings, 2),
                    "risk_level": risk,
                    "recommended_action": f"Resize from {current_type} to {rec_type}",
                    "current_config": {"instance_type": current_type},
                    "recommended_config": {"instance_type": rec_type},
                    "source": "compute-optimizer",
                    "account_id": account_id,
                    "dismissed": False,
                    "created_at": datetime.now(tz=UTC).isoformat(),
                })

            # ASG recommendations (paginated)
            asg_recs = await self.paginate_sync_call(
                client,
                "get_auto_scaling_group_recommendations",
                result_key="autoScalingGroupRecommendations",
                token_key="nextToken",
                token_param="nextToken",
            )

            for asg in asg_recs:
                asg_arn = asg.get("autoScalingGroupArn", "")
                asg_name = asg.get("autoScalingGroupName", "")
                finding = asg.get("finding", "")

                if finding != "NOT_OPTIMIZED":
                    continue

                current_cfg = asg.get("currentConfiguration", {})
                current_type = current_cfg.get("instanceType", "")
                options = asg.get("recommendationOptions", [])
                if not options:
                    continue

                best = options[0]
                best_cfg = best.get("configuration", {})
                rec_type = best_cfg.get("instanceType", current_type)

                current_price = self._estimate_monthly_price(current_type)
                rec_price = self._estimate_monthly_price(rec_type)
                savings = max(0.0, current_price - rec_price)

                recs.append({
                    "id": _make_id("compute-optimizer", asg_name, "right-sizing"),
                    "type": "right-sizing",
                    "resource_id": asg_name,
                    "resource_arn": asg_arn,
                    "resource_type": "Auto Scaling Group",
                    "region": self._region_from_arn(asg_arn),
                    "current_cost": round(current_price, 2),
                    "estimated_savings": round(savings, 2),
                    "risk_level": "medium",
                    "recommended_action": f"Resize ASG instances from {current_type} to {rec_type}",
                    "current_config": {"instance_type": current_type},
                    "recommended_config": {"instance_type": rec_type},
                    "source": "compute-optimizer",
                    "account_id": account_id,
                    "dismissed": False,
                    "created_at": datetime.now(tz=UTC).isoformat(),
                })

        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            if error_code == "AccessDeniedException":
                logger.warning(
                    "Compute Optimizer access denied for account %s", account_id
                )
            else:
                logger.error(
                    "Compute Optimizer collection failed for %s",
                    account_id, exc_info=True,
                )

        return recs

    async def _collect_trusted_advisor(
        self, account_id: str, role_arn: str, external_id: str
    ) -> list[dict[str, Any]]:
        """Collect cost optimization checks from Trusted Advisor."""
        recs: list[dict[str, Any]] = []

        try:
            client = await self.get_client_for_region(
                "support", account_id, "us-east-1", role_arn, external_id
            )
            if client is None:
                return recs

            # Get all checks (paginated via paginate_sync_call)
            checks = await self.paginate_sync_call(
                client,
                "describe_trusted_advisor_checks",
                result_key="checks",
                token_key="nextToken",
                token_param="nextToken",
                language="en",
            )

            # Filter for cost optimization category
            cost_checks = [c for c in checks if c.get("category") == "cost_optimizing"]

            for check in cost_checks:
                check_id = check.get("id", "")
                check_name = check.get("name", "")

                try:
                    result_resp = await asyncio.to_thread(
                        client.describe_trusted_advisor_check_result,
                        checkId=check_id,
                        language="en",
                    )
                except Exception:
                    logger.debug("Could not get TA check result for %s", check_id)
                    continue

                result = result_resp.get("result", {})
                flagged = result.get("flaggedResources", [])

                for resource in flagged:
                    metadata = resource.get("metadata", [])
                    resource_id = (
                        metadata[1] if len(metadata) > 1
                        else resource.get("resourceId", "")
                    )
                    region = metadata[0] if metadata else "us-east-1"
                    estimated_savings_str = metadata[-1] if metadata else "0"

                    try:
                        savings = float(estimated_savings_str.replace("$", "").replace(",", ""))
                    except (ValueError, AttributeError):
                        savings = 0.0

                    if savings <= 0:
                        continue

                    name_lower = check_name.lower()
                    rec_type = (
                        "idle" if "idle" in name_lower or "underutilized" in name_lower
                        else "right-sizing"
                    )

                    recs.append({
                        "id": _make_id("trusted-advisor", resource_id, rec_type),
                        "type": rec_type,
                        "resource_id": resource_id,
                        "resource_arn": "",
                        "resource_type": check_name,
                        "region": region,
                        "current_cost": savings,
                        "estimated_savings": round(savings, 2),
                        "risk_level": "low",
                        "recommended_action": f"{check_name}: review and optimize",
                        "current_config": {},
                        "recommended_config": {},
                        "source": "trusted-advisor",
                        "account_id": account_id,
                        "dismissed": False,
                        "created_at": datetime.now(tz=UTC).isoformat(),
                    })

        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            if error_code == "SubscriptionRequiredException":
                logger.info(
                    "Trusted Advisor requires Business/Enterprise support for account %s",
                    account_id,
                )
            elif error_code == "AccessDeniedException":
                logger.warning("Trusted Advisor access denied for account %s", account_id)
            else:
                logger.error(
                    "Trusted Advisor collection failed for %s",
                    account_id, exc_info=True,
                )

        return recs

    async def _collect_ri_sp_coverage(
        self, account_id: str, role_arn: str, external_id: str
    ) -> list[dict[str, Any]]:
        """Collect RI and Savings Plans coverage gaps from Cost Explorer."""
        recs: list[dict[str, Any]] = []

        try:
            client = await self.get_client_for_region(
                "ce", account_id, "us-east-1", role_arn, external_id
            )
            if client is None:
                return recs

            now = datetime.now(tz=UTC)
            start_date = (now - timedelta(days=30)).strftime("%Y-%m-%d")
            end_date = now.strftime("%Y-%m-%d")
            time_period = {"Start": start_date, "End": end_date}

            # RI coverage (paginated)
            ri_results = await self.paginate_sync_call(
                client,
                "get_reservation_coverage",
                result_key="CoveragesByTime",
                token_key="NextPageToken",
                token_param="NextPageToken",
                TimePeriod=time_period,
                Granularity="MONTHLY",
            )

            for coverage_period in ri_results:
                total_coverage = coverage_period.get("Total", {})
                coverage_hours = total_coverage.get("CoverageHours", {})
                pct = float(coverage_hours.get("CoverageHoursPercentage", "100"))

                if pct < 80:
                    on_demand_hours = float(coverage_hours.get("OnDemandHours", "0"))
                    # Rough estimate: 20% savings from RI vs on-demand
                    est_savings = round(on_demand_hours * 0.05 * (80 - pct) / 100, 2)
                    if est_savings > 0:
                        recs.append({
                            "id": _make_id("cost-explorer", f"{account_id}-ri", "ri-sp"),
                            "type": "ri-sp",
                            "resource_id": account_id,
                            "resource_arn": "",
                            "resource_type": "Reserved Instance Coverage",
                            "region": "global",
                            "current_cost": round(on_demand_hours * 0.05, 2),
                            "estimated_savings": est_savings,
                            "risk_level": "low",
                            "recommended_action": (
                            f"RI coverage is {pct:.0f}%. "
                            "Consider purchasing Reserved Instances."
                        ),
                            "current_config": {"coverage_percentage": round(pct, 1)},
                            "recommended_config": {"target_coverage_percentage": 80},
                            "source": "cost-explorer",
                            "account_id": account_id,
                            "dismissed": False,
                            "created_at": datetime.now(tz=UTC).isoformat(),
                        })

            # Savings Plans coverage (paginated)
            sp_results = await self.paginate_sync_call(
                client,
                "get_savings_plans_coverage",
                result_key="SavingsPlansCoverages",
                token_key="NextPageToken",
                token_param="NextPageToken",
                TimePeriod=time_period,
                Granularity="MONTHLY",
            )

            for sp_period in sp_results:
                coverage = sp_period.get("Coverage", {})
                sp_pct = float(coverage.get("CoveragePercentage", "100"))
                on_demand = float(coverage.get("OnDemandCost", "0"))

                if sp_pct < 80 and on_demand > 0:
                    est_savings = round(on_demand * 0.2 * (80 - sp_pct) / 100, 2)
                    if est_savings > 0:
                        recs.append({
                            "id": _make_id("cost-explorer", f"{account_id}-sp", "ri-sp"),
                            "type": "ri-sp",
                            "resource_id": account_id,
                            "resource_arn": "",
                            "resource_type": "Savings Plans Coverage",
                            "region": "global",
                            "current_cost": round(on_demand, 2),
                            "estimated_savings": est_savings,
                            "risk_level": "low",
                            "recommended_action": (
                            f"Savings Plans coverage is {sp_pct:.0f}%. "
                            "Consider purchasing Savings Plans."
                        ),
                            "current_config": {"coverage_percentage": round(sp_pct, 1)},
                            "recommended_config": {"target_coverage_percentage": 80},
                            "source": "cost-explorer",
                            "account_id": account_id,
                            "dismissed": False,
                            "created_at": datetime.now(tz=UTC).isoformat(),
                        })

        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            if error_code == "AccessDeniedException":
                logger.warning(
                    "Cost Explorer RI/SP access denied for account %s", account_id
                )
            else:
                logger.error(
                    "RI/SP coverage collection failed for %s",
                    account_id, exc_info=True,
                )

        return recs

    def _deduplicate(self, recs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Deduplicate: same resource + type keeps highest-scoring source."""
        best: dict[str, dict[str, Any]] = {}
        for r in recs:
            key = f"{r.get('resource_id')}:{r.get('type')}"
            score = _score(
                float(r.get("estimated_savings", 0)),
                str(r.get("risk_level", "low")),
            )
            existing = best.get(key)
            if existing is None:
                best[key] = {**r, "_score": score}
            else:
                if score > float(existing.get("_score", 0)):
                    best[key] = {**r, "_score": score}

        # Remove internal _score field
        result = []
        for r in best.values():
            r.pop("_score", None)
            result.append(r)
        return result

    @staticmethod
    def _region_from_arn(arn: str) -> str:
        """Extract region from an ARN."""
        parts = arn.split(":")
        if len(parts) >= 4:
            return parts[3]
        return "us-east-1"

    @staticmethod
    def _estimate_monthly_price(instance_type: str) -> float:
        """Rough monthly price estimate for common instance types.

        This is a simplified lookup. In production, use the Pricing API.
        """
        prices: dict[str, float] = {
            "t3.micro": 7.59,
            "t3.small": 15.18,
            "t3.medium": 30.37,
            "t3.large": 60.74,
            "t3.xlarge": 121.47,
            "m5.large": 69.91,
            "m5.xlarge": 139.82,
            "m5.2xlarge": 279.65,
            "m5.4xlarge": 559.30,
            "m6i.large": 69.91,
            "m6i.xlarge": 139.82,
            "c5.large": 62.05,
            "c5.xlarge": 124.10,
            "r5.large": 91.25,
            "r5.xlarge": 182.50,
        }
        return prices.get(instance_type, 100.0)
