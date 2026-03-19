"""Compliance API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.compliance import (
    ComplianceControlResourcesResponse,
    ComplianceEvaluation,
    ComplianceFrameworksResponse,
    ComplianceRulesResponse,
)
from src.services.compliance_service import ComplianceService

router = APIRouter(tags=["compliance"])

_compliance_service = ComplianceService()


@router.get("/compliance/frameworks", response_model=ComplianceFrameworksResponse)
@limiter.limit("30/minute")
async def get_frameworks(
    request: Request,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> ComplianceFrameworksResponse:
    """List available compliance frameworks."""
    return _compliance_service.get_frameworks()


@router.get("/compliance/evaluate", response_model=ComplianceEvaluation)
@limiter.limit("30/minute")
async def evaluate_framework(
    request: Request,
    framework: str = Query(default="cis"),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> ComplianceEvaluation:
    """Run or get evaluation for a compliance framework."""
    try:
        return await _compliance_service.evaluate_framework(framework)
    except ValueError as e:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get(
    "/compliance/controls/{control_id}/resources",
    response_model=ComplianceControlResourcesResponse,
)
@limiter.limit("30/minute")
async def get_control_resources(
    request: Request,
    control_id: str,
    framework: str = Query(default="cis"),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> ComplianceControlResourcesResponse:
    """Get non-compliant resources for a specific control."""
    return await _compliance_service.get_control_resources(control_id, framework)


@router.get("/compliance/rules", response_model=ComplianceRulesResponse)
@limiter.limit("30/minute")
async def get_rules(
    request: Request,
    framework: str = Query(default="cis"),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> ComplianceRulesResponse:
    """List all built-in rules for a framework."""
    try:
        return await _compliance_service.get_rules(framework)
    except ValueError as e:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/compliance/report")
@limiter.limit("30/minute")
async def get_report(
    request: Request,
    framework: str = Query(default="cis"),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> Response:
    """Export compliance report as CSV."""
    try:
        csv_content = await _compliance_service.generate_report(framework)
    except ValueError as e:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail=str(e)) from e

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="compliance-{framework}.csv"'
        },
    )
