"""Bookmark service: DynamoDB CRUD for saved views."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

import boto3

from src.config import settings
from src.models.bookmark import Bookmark

logger = logging.getLogger(__name__)


def _get_table_name() -> str:
    return f"{settings.dynamodb_table_prefix}-saved-views"


def _get_dynamodb_table() -> Any:
    dynamodb = boto3.resource("dynamodb", region_name=settings.aws_region)
    return dynamodb.Table(_get_table_name())


async def list_bookmarks(user_id: str) -> list[Bookmark]:
    """List all bookmarks for a user."""
    try:
        table = _get_dynamodb_table()
        response = table.query(
            KeyConditionExpression="userId = :uid",
            ExpressionAttributeValues={":uid": user_id},
        )
        items = response.get("Items", [])
        return [_item_to_bookmark(item) for item in items]
    except Exception:
        logger.warning("Failed to list bookmarks for %s", user_id, exc_info=True)
        return []


async def create_bookmark(
    user_id: str, name: str, view_state: dict[str, Any]
) -> Bookmark:
    """Create a new bookmark."""
    bookmark_id = str(uuid.uuid4())
    now = datetime.now(UTC).isoformat()
    import json

    item = {
        "userId": user_id,
        "viewId": bookmark_id,
        "name": name,
        "viewState": json.dumps(view_state),
        "createdAt": now,
    }
    table = _get_dynamodb_table()
    table.put_item(Item=item)

    return Bookmark(
        bookmark_id=bookmark_id,
        user_id=user_id,
        name=name,
        view_state=view_state,
        created_at=now,
    )


async def delete_bookmark(bookmark_id: str, user_id: str) -> bool:
    """Delete a bookmark (owner only)."""
    table = _get_dynamodb_table()
    try:
        table.delete_item(
            Key={"userId": user_id, "viewId": bookmark_id},
            ConditionExpression="attribute_exists(userId)",
        )
        return True
    except Exception:
        logger.warning("Failed to delete bookmark %s", bookmark_id, exc_info=True)
        return False


def _item_to_bookmark(item: dict[str, object]) -> Bookmark:
    """Convert DynamoDB item to Bookmark model."""
    import json

    view_state_raw = item.get("viewState", "{}")
    if isinstance(view_state_raw, str):
        try:
            view_state = json.loads(view_state_raw)
        except (json.JSONDecodeError, TypeError):
            view_state = {}
    else:
        view_state = view_state_raw if isinstance(view_state_raw, dict) else {}

    return Bookmark(
        bookmark_id=str(item.get("viewId", "")),
        user_id=str(item.get("userId", "")),
        name=str(item.get("name", "")),
        view_state=view_state,
        created_at=str(item.get("createdAt", "")),
    )
