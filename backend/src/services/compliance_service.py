"""Compliance service: evaluation orchestration, grading, caching."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from src.models.compliance import (
    ComplianceCategoryScore,
    ComplianceControlResourcesResponse,
    ComplianceEvaluation,
    ComplianceFramework,
    ComplianceFrameworksResponse,
    ComplianceResource,
    ComplianceRulesResponse,
    ComplianceTrendPoint,
    calculate_grade,
)
from src.services.cache_service import cache_get_json, cache_set_json
from src.services.compliance_report_generator import generate_csv_report
from src.services.compliance_securityhub_service import (
    FRAMEWORK_NAMES,
    SecurityHubComplianceService,
)

logger = logging.getLogger(__name__)

COMPLIANCE_CACHE_TTL = 3600  # 1 hour

FRAMEWORKS = [
    ComplianceFramework(
        id="cis",
        name="CIS AWS Foundations Benchmark",
        version="1.4.0",
        control_count=0,
        is_builtin=True,
        coming_soon=False,
    ),
    ComplianceFramework(
        id="pci-dss",
        name="PCI DSS",
        version="3.2.1",
        control_count=0,
        is_builtin=True,
        coming_soon=False,
    ),
    ComplianceFramework(
        id="aws-foundational",
        name="AWS Foundational Security Best Practices",
        version="1.0.0",
        control_count=0,
        is_builtin=True,
        coming_soon=False,
    ),
]

VALID_FRAMEWORK_IDS = {f.id for f in FRAMEWORKS}

_securityhub_service = SecurityHubComplianceService()


class ComplianceService:
    """Service for compliance evaluation and reporting."""

    def __init__(self) -> None:
        self._sh = _securityhub_service

    def get_frameworks(self) -> ComplianceFrameworksResponse:
        """List available compliance frameworks."""
        return ComplianceFrameworksResponse(frameworks=FRAMEWORKS)

    async def evaluate_framework(
        self, framework_id: str
    ) -> ComplianceEvaluation:
        """Run or retrieve cached evaluation for a framework."""
        if framework_id not in VALID_FRAMEWORK_IDS:
            raise ValueError(f"Unknown framework: {framework_id}")

        # Check cache first
        cached = await cache_get_json(f"compliance:evaluation:{framework_id}")
        if isinstance(cached, dict):
            try:
                return ComplianceEvaluation.model_validate(cached)
            except Exception:
                logger.warning("Failed to deserialize cached evaluation for %s", framework_id)

        # Run live evaluation from Security Hub findings
        return await self._run_evaluation(framework_id)

    async def _run_evaluation(
        self, framework_id: str
    ) -> ComplianceEvaluation:
        """Run evaluation using Security Hub cached findings."""
        controls, per_control_resources = await self._sh.evaluate_framework(
            framework_id
        )

        # Cache non-compliant resources per control
        for control_id, resources in per_control_resources.items():
            await cache_set_json(
                f"compliance:controls:{framework_id}:{control_id}",
                [r.model_dump() for r in resources],
                ttl=COMPLIANCE_CACHE_TTL,
            )

        # Build category scores
        categories: dict[str, dict[str, int]] = {}
        for control in controls:
            cat = control.category
            if cat not in categories:
                categories[cat] = {"passing": 0, "failing": 0}
            if control.status == "PASS":
                categories[cat]["passing"] += 1
            else:
                categories[cat]["failing"] += 1

        total = len(controls)
        passing = sum(1 for c in controls if c.status == "PASS")
        failing = total - passing
        percentage = (passing / total * 100) if total > 0 else 100.0
        grade = calculate_grade(percentage)

        category_scores = [
            ComplianceCategoryScore(
                name=cat_name,
                score=(
                    counts["passing"]
                    / (counts["passing"] + counts["failing"])
                    * 100
                )
                if (counts["passing"] + counts["failing"]) > 0
                else 100.0,
                passing=counts["passing"],
                failing=counts["failing"],
            )
            for cat_name, counts in sorted(categories.items())
        ]

        now = datetime.now(UTC).isoformat()
        trend = [ComplianceTrendPoint(date=now[:10], percentage=round(percentage, 1))]

        evaluation = ComplianceEvaluation(
            framework_id=framework_id,
            framework_name=FRAMEWORK_NAMES.get(framework_id, framework_id),
            evaluated_at=now,
            grade=grade,
            compliance_percentage=round(percentage, 1),
            total_controls=total,
            passing=passing,
            failing=failing,
            categories=category_scores,
            controls=controls,
            trend=trend,
        )

        # Cache the evaluation
        await cache_set_json(
            f"compliance:evaluation:{framework_id}",
            evaluation.model_dump(),
            ttl=COMPLIANCE_CACHE_TTL,
        )

        return evaluation

    async def get_control_resources(
        self, control_id: str, framework_id: str = "cis"
    ) -> ComplianceControlResourcesResponse:
        """Get non-compliant resources for a control."""
        cached = await cache_get_json(
            f"compliance:controls:{framework_id}:{control_id}"
        )

        resources: list[ComplianceResource] = []
        control_name = control_id

        if isinstance(cached, list):
            for item in cached:
                if isinstance(item, dict):
                    try:
                        resources.append(ComplianceResource.model_validate(item))
                    except Exception:
                        logger.warning(
                            "Failed to parse cached resource for %s", control_id
                        )

        # Try to get control name from evaluation cache
        eval_cached = await cache_get_json(f"compliance:evaluation:{framework_id}")
        if isinstance(eval_cached, dict):
            controls_raw = eval_cached.get("controls", [])
            if isinstance(controls_raw, list):
                for ctrl in controls_raw:
                    if isinstance(ctrl, dict) and ctrl.get("control_id") == control_id:
                        control_name = str(ctrl.get("name", control_id))
                        break

        return ComplianceControlResourcesResponse(
            control_id=control_id,
            control_name=control_name,
            resources=resources,
            total=len(resources),
        )

    async def get_rules(self, framework_id: str) -> ComplianceRulesResponse:
        """List Security Hub controls for a framework."""
        if framework_id not in VALID_FRAMEWORK_IDS:
            raise ValueError(f"Unknown framework: {framework_id}")

        controls = await self._sh.get_controls_for_framework(framework_id)

        return ComplianceRulesResponse(
            framework_id=framework_id,
            rules=controls,
            total=len(controls),
        )

    async def generate_report(self, framework_id: str) -> str:
        """Generate a CSV compliance report."""
        evaluation = await self.evaluate_framework(framework_id)
        return generate_csv_report(evaluation)
