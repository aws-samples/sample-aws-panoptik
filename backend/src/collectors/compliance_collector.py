"""Compliance collector: background evaluation worker."""

from __future__ import annotations

import logging

from src.collectors.base_collector import BaseCollector
from src.services.compliance_service import ComplianceService

logger = logging.getLogger(__name__)


class ComplianceCollector(BaseCollector):
    """Background worker that evaluates compliance rules on a schedule."""

    async def run(self) -> None:
        """Run compliance evaluation for all active frameworks."""
        service = ComplianceService()
        frameworks_response = service.get_frameworks()

        for framework in frameworks_response.frameworks:
            if framework.coming_soon:
                logger.debug("Skipping coming-soon framework: %s", framework.id)
                continue

            logger.info("Running compliance evaluation for framework: %s", framework.id)
            try:
                evaluation = await service.evaluate_framework(framework.id)
                logger.info(
                    "Compliance evaluation complete for %s: grade=%s, percentage=%.1f%%",
                    framework.id,
                    evaluation.grade.value,
                    evaluation.compliance_percentage,
                )
            except Exception:
                logger.error(
                    "Compliance evaluation failed for framework %s",
                    framework.id,
                    exc_info=True,
                )
