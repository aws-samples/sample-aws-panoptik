"""Drift detection API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.drift import (
    DriftDiff,
    DriftSummary,
    ResourceDrift,
    StackDriftSummary,
)
from src.services.drift_service import DriftService

router = APIRouter(tags=["drift"])

_drift_service = DriftService()


@router.get("/drift/summary", response_model=DriftSummary)
@limiter.limit("30/minute")
async def get_drift_summary(
    request: Request,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> DriftSummary:
    """Get aggregated drift summary."""
    return await _drift_service.get_summary()


@router.get("/drift/stacks", response_model=list[StackDriftSummary])
@limiter.limit("30/minute")
async def get_drift_stacks(
    request: Request,
    status: str | None = Query(default=None),
    sort: str | None = Query(default=None),
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[StackDriftSummary]:
    """Get list of stacks with drift status."""
    return await _drift_service.get_stacks(
        status_filter=status, sort_by=sort, account_id=account_id
    )


@router.get("/drift/stacks/resources", response_model=list[ResourceDrift])
@limiter.limit("30/minute")
async def get_stack_resources(
    request: Request,
    stack_id: str = Query(..., description="CloudFormation stack ID (ARN)"),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[ResourceDrift]:
    """Get drifted resources for a specific stack."""
    return await _drift_service.get_stack_resources(stack_id)


@router.get("/drift/resources/diff", response_model=DriftDiff)
@limiter.limit("30/minute")
async def get_resource_diff(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> DriftDiff:
    """Get JSON diff for a drifted resource."""
    diff = await _drift_service.get_resource_diff(resource_id)
    if diff is None:
        raise HTTPException(status_code=404, detail="Resource diff not found")
    return diff


