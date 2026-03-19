"""Pydantic models for saved views (bookmarks)."""

from typing import Any

from pydantic import BaseModel, Field


class BookmarkCreate(BaseModel):
    """Request body for creating a bookmark."""

    name: str = Field(min_length=1, max_length=100)
    view_state: dict[str, Any] = Field(default_factory=dict)


class Bookmark(BaseModel):
    """A saved view bookmark."""

    bookmark_id: str
    user_id: str
    name: str
    view_state: dict[str, Any] = Field(default_factory=dict)
    created_at: str
