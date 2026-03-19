"""NL search API endpoint."""

from fastapi import APIRouter, Depends, Request

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.search import SearchRequest, SearchResult
from src.services.search_service import search

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResult)
@limiter.limit("10/minute")
async def nl_search(
    request: Request,
    body: SearchRequest,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> SearchResult:
    """Natural language search over AWS resources."""
    return await search(body.query)
