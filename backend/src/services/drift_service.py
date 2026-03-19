"""Drift service: orchestrates drift data retrieval, caching, diff computation."""

from __future__ import annotations

import logging

from src.models.drift import (
    DriftDiff,
    DriftSummary,
    ResourceDrift,
    StackDriftSummary,
)
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)


class DriftService:
    """Service for drift data retrieval and scan orchestration."""

    async def get_summary(self) -> DriftSummary:
        """Get aggregated drift summary from cache."""
        cached = await cache_get_json("drift:summary")
        if isinstance(cached, dict):
            try:
                return DriftSummary.model_validate(cached)
            except Exception:
                logger.warning("Failed to deserialize cached drift summary")
        return DriftSummary()

    async def get_stacks(
        self,
        status_filter: str | None = None,
        sort_by: str | None = None,
        account_id: str | None = None,
    ) -> list[StackDriftSummary]:
        """Get list of stack drift summaries from cache."""
        cached = await cache_get_json("drift:stacks")
        if not isinstance(cached, list):
            return []

        stacks: list[StackDriftSummary] = []
        for item in cached:
            if isinstance(item, dict):
                try:
                    stack = StackDriftSummary.model_validate(item)
                    if status_filter and stack.drift_status != status_filter:
                        continue
                    if account_id and stack.account_id != account_id:
                        continue
                    stacks.append(stack)
                except Exception:
                    logger.warning("Failed to parse cached stack drift entry")

        if sort_by == "drifted_resources":
            stacks.sort(key=lambda s: s.drifted_resources, reverse=True)
        elif sort_by == "stack_name":
            stacks.sort(key=lambda s: s.stack_name)
        elif sort_by == "total_resources":
            stacks.sort(key=lambda s: s.total_resources, reverse=True)

        return stacks

    async def get_stack_resources(self, stack_id: str) -> list[ResourceDrift]:
        """Get resource drifts for a specific stack."""
        cached = await cache_get_json(f"drift:resources:{stack_id}")
        if not isinstance(cached, list):
            return []

        resources: list[ResourceDrift] = []
        for item in cached:
            if isinstance(item, dict):
                try:
                    resources.append(ResourceDrift.model_validate(item))
                except Exception:
                    logger.warning("Failed to parse cached resource drift entry")
        return resources

    async def get_resource_diff(self, resource_id: str) -> DriftDiff | None:
        """Compute diff for a specific drifted resource."""
        # resource_id format: stack_id:logical_id
        parts = resource_id.split(":", 1)
        if len(parts) < 2:
            return None

        stack_id = parts[0]
        # The stack_id itself may contain colons (ARN), so rejoin properly
        # resource_id = "arn:aws:...:stack/Name/uuid:LogicalId"
        # We need to find the resource in the cached list
        resources = await self.get_stack_resources(stack_id)

        # If no results, try to find by iterating all cached stacks
        if not resources:
            # Search across all stacks
            cached_stacks = await cache_get_json("drift:stacks")
            if isinstance(cached_stacks, list):
                for stack_item in cached_stacks:
                    if isinstance(stack_item, dict):
                        sid = str(stack_item.get("stack_id", ""))
                        stack_resources = await self.get_stack_resources(sid)
                        for r in stack_resources:
                            if r.resource_id == resource_id:
                                return DriftDiff(
                                    declared=r.expected_properties,
                                    actual=r.actual_properties,
                                    changes=r.property_differences,
                                )
            return None

        for r in resources:
            if r.resource_id == resource_id:
                return DriftDiff(
                    declared=r.expected_properties,
                    actual=r.actual_properties,
                    changes=r.property_differences,
                )
        return None

