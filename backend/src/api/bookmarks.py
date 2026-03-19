"""CRUD API endpoints for bookmarks (saved views)."""

from fastapi import APIRouter, Depends, HTTPException, Request

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.bookmark import Bookmark, BookmarkCreate
from src.services import bookmark_service

router = APIRouter(tags=["bookmarks"])


@router.get("/bookmarks", response_model=list[Bookmark])
@limiter.limit("30/minute")
async def list_bookmarks(
    request: Request,
    user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> list[Bookmark]:
    """List user's bookmarks."""
    return await bookmark_service.list_bookmarks(user.sub)


@router.post("/bookmarks", response_model=Bookmark, status_code=201)
@limiter.limit("30/minute")
async def create_bookmark(
    request: Request,
    body: BookmarkCreate,
    user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> Bookmark:
    """Create a bookmark."""
    return await bookmark_service.create_bookmark(
        user_id=user.sub,
        name=body.name,
        view_state=body.view_state,
    )


@router.delete("/bookmarks/{bookmark_id}", status_code=204)
@limiter.limit("30/minute")
async def delete_bookmark(
    request: Request,
    bookmark_id: str,
    user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> None:
    """Delete a bookmark."""
    deleted = await bookmark_service.delete_bookmark(
        bookmark_id=bookmark_id,
        user_id=user.sub,
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="Bookmark not found")
