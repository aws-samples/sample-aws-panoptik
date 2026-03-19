"""Incident Commander API endpoints."""


from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.incident import (
    Incident,
    IncidentHypothesis,
    IncidentListResponse,
    IncidentSeverity,
    IncidentStatus,
    StatusUpdateRequest,
)
from src.services.incident_ai_service import generate_hypotheses
from src.services.incident_service import (
    get_incident,
    list_incidents,
    update_status,
)

router = APIRouter(tags=["incidents"])


@router.get("/incidents", response_model=IncidentListResponse)
@limiter.limit("30/minute")
async def get_incidents(
    request: Request,
    status_param: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> IncidentListResponse:
    """List all incidents with optional filters."""
    status_filter = None
    if status_param:
        try:
            status_filter = IncidentStatus(status_param.upper())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {status_param}",
            ) from None

    severity_filter = None
    if severity:
        try:
            severity_filter = IncidentSeverity(severity.upper())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid severity: {severity}",
            ) from None

    incidents = await list_incidents(
        status_filter=status_filter, severity_filter=severity_filter
    )
    return IncidentListResponse(incidents=incidents, total=len(incidents))


@router.get("/incidents/{incident_id}", response_model=Incident)
@limiter.limit("60/minute")
async def get_incident_detail(
    request: Request,
    incident_id: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> Incident:
    """Get a single incident with full timeline."""
    incident = await get_incident(incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {incident_id} not found",
        )
    return incident


@router.post("/incidents/{incident_id}/status", response_model=Incident)
@limiter.limit("10/minute")
async def update_incident_status(
    request: Request,
    incident_id: str,
    body: StatusUpdateRequest,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> Incident:
    """Update incident status with validated transition."""
    try:
        incident = await update_status(incident_id, body.status)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from None

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {incident_id} not found",
        )
    return incident


@router.get("/incidents/{incident_id}/hypotheses", response_model=list[IncidentHypothesis])
@limiter.limit("10/minute")
async def get_incident_hypotheses(
    request: Request,
    incident_id: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[IncidentHypothesis]:
    """Get AI-generated hypotheses for an incident. Triggers generation if not cached."""
    # Verify incident exists
    incident = await get_incident(incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {incident_id} not found",
        )
    return await generate_hypotheses(incident_id)
