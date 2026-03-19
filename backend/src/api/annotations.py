"""CRUD API endpoints for resource annotations."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.annotation import Annotation, AnnotationCreate, AnnotationUpdate
from src.models.auth import CurrentUser
from src.services import annotation_service

router = APIRouter(tags=["annotations"])


@router.get("/resources/annotations", response_model=list[Annotation])
@limiter.limit("30/minute")
async def list_annotations(
    request: Request,
    resource_id: str = Query(...),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[Annotation]:
    """List annotations for a resource."""
    return await annotation_service.list_annotations(resource_id)


@router.post("/resources/annotations", response_model=Annotation, status_code=201)
@limiter.limit("30/minute")
async def create_annotation(
    request: Request,
    body: AnnotationCreate,
    resource_id: str = Query(...),
    user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> Annotation:
    """Create an annotation on a resource."""
    return await annotation_service.create_annotation(
        resource_arn=resource_id,
        text=body.text,
        user_id=user.sub,
        user_name=user.username,
    )


@router.put("/annotations/{annotation_id}", response_model=Annotation)
@limiter.limit("30/minute")
async def update_annotation(
    request: Request,
    annotation_id: str,
    body: AnnotationUpdate,
    user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> Annotation:
    """Update an annotation (owner only)."""
    result = await annotation_service.update_annotation(
        annotation_id=annotation_id,
        text=body.text,
        user_id=user.sub,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Annotation not found or not owned by user")
    return result


@router.delete("/annotations/{annotation_id}", status_code=204)
@limiter.limit("30/minute")
async def delete_annotation(
    request: Request,
    annotation_id: str,
    user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> None:
    """Delete an annotation (owner only)."""
    deleted = await annotation_service.delete_annotation(
        annotation_id=annotation_id,
        user_id=user.sub,
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Annotation not found or not owned by user")
