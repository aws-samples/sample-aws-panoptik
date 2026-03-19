"""Annotation service: DynamoDB CRUD for resource annotations."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

import boto3

from src.config import settings
from src.models.annotation import Annotation

logger = logging.getLogger(__name__)


def _get_table_name() -> str:
    return f"{settings.dynamodb_table_prefix}-annotations"


def _get_dynamodb_table() -> Any:
    dynamodb = boto3.resource("dynamodb", region_name=settings.aws_region)
    return dynamodb.Table(_get_table_name())


async def list_annotations(resource_arn: str) -> list[Annotation]:
    """List all annotations for a resource."""
    try:
        table = _get_dynamodb_table()
        response = table.query(
            KeyConditionExpression="resourceArn = :arn",
            ExpressionAttributeValues={":arn": resource_arn},
        )
        items = response.get("Items", [])
        return [_item_to_annotation(item) for item in items]
    except Exception:
        logger.warning("Failed to list annotations for %s", resource_arn, exc_info=True)
        return []


async def create_annotation(
    resource_arn: str, text: str, user_id: str, user_name: str
) -> Annotation:
    """Create a new annotation on a resource."""
    annotation_id = str(uuid.uuid4())
    now = datetime.now(UTC).isoformat()
    item = {
        "resourceArn": resource_arn,
        "sortKey": f"{user_id}#{now}",
        "annotationId": annotation_id,
        "text": text,
        "userId": user_id,
        "userName": user_name,
        "createdAt": now,
        "updatedAt": now,
    }
    table = _get_dynamodb_table()
    table.put_item(Item=item)

    return Annotation(
        annotation_id=annotation_id,
        resource_arn=resource_arn,
        user_id=user_id,
        user_name=user_name,
        text=text,
        created_at=now,
        updated_at=now,
    )


async def update_annotation(
    annotation_id: str, text: str, user_id: str
) -> Annotation | None:
    """Update an annotation (owner only). Scans for the annotation by ID."""
    table = _get_dynamodb_table()
    # TODO(v2): Add GSI on annotationId for O(1) lookup. Scan is acceptable
    # for v1 with low annotation volume but will not scale.
    response = table.scan(
        FilterExpression="annotationId = :aid",
        ExpressionAttributeValues={":aid": annotation_id},
    )
    items = response.get("Items", [])
    if not items:
        return None

    item = items[0]
    if item.get("userId") != user_id:
        return None  # ownership check

    now = datetime.now(UTC).isoformat()
    table.update_item(
        Key={"resourceArn": item["resourceArn"], "sortKey": item["sortKey"]},
        UpdateExpression="SET #text = :text, updatedAt = :now",
        ExpressionAttributeNames={"#text": "text"},
        ExpressionAttributeValues={":text": text, ":now": now},
    )

    return _item_to_annotation({**item, "text": text, "updatedAt": now})


async def delete_annotation(annotation_id: str, user_id: str) -> bool:
    """Delete an annotation (owner only)."""
    table = _get_dynamodb_table()
    # TODO(v2): Add GSI on annotationId for O(1) lookup instead of scan.
    response = table.scan(
        FilterExpression="annotationId = :aid",
        ExpressionAttributeValues={":aid": annotation_id},
    )
    items = response.get("Items", [])
    if not items:
        return False

    item = items[0]
    if item.get("userId") != user_id:
        return False

    table.delete_item(
        Key={"resourceArn": item["resourceArn"], "sortKey": item["sortKey"]},
    )
    return True


def _item_to_annotation(item: dict[str, object]) -> Annotation:
    """Convert DynamoDB item to Annotation model."""
    return Annotation(
        annotation_id=str(item.get("annotationId", "")),
        resource_arn=str(item.get("resourceArn", "")),
        user_id=str(item.get("userId", "")),
        user_name=str(item.get("userName", "")),
        text=str(item.get("text", "")),
        created_at=str(item.get("createdAt", "")),
        updated_at=str(item.get("updatedAt", "")),
    )
