"""NL search service: Amazon Bedrock Claude integration, query parsing, result assembly."""

from __future__ import annotations

import asyncio
import json
import logging
import re

import boto3

from src.config import settings
from src.models.search import SearchResult, StructuredFilter
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a search query parser for an AWS resource monitoring dashboard.
Given a natural language query, extract structured filters as JSON.

Output ONLY valid JSON with this schema (omit empty fields):
{
  "services": ["EC2", "S3", ...],
  "regions": ["us-east-1", ...],
  "tags": {"key": "value"},
  "health": ["healthy", "warning", "critical"],
  "attributes": {"key": "value"},
  "cost_threshold": 100.0,
  "name_pattern": "pattern"
}

Rules:
- Map service names to AWS service codes (e.g., "Lambda" -> "Lambda", "buckets" -> "S3")
- Map region descriptions to AWS region codes
- Extract tag filters from phrases like "tagged with X=Y"
- Extract health/status filters
- Extract cost thresholds from phrases like "costing more than $X"
- For name/keyword searches, use name_pattern
- Output JSON only, no explanations"""


def _get_bedrock_client() -> boto3.client:
    """Get an Amazon Bedrock runtime client."""
    return boto3.client("bedrock-runtime", region_name=settings.bedrock_region)


async def parse_query(query: str) -> StructuredFilter:
    """Parse NL query into structured filter using Amazon Bedrock Claude.

    Falls back to keyword-based filter if Amazon Bedrock is unavailable.
    """
    try:
        client = _get_bedrock_client()
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 256,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": query}],
        })

        response = await asyncio.to_thread(
            client.invoke_model,
            modelId=settings.bedrock_model_id,
            contentType="application/json",
            body=body,
        )

        result = json.loads(response["body"].read())
        content_blocks = result.get("content", [])
        if not content_blocks:
            logger.warning("Amazon Bedrock returned empty content for query: %s", query)
            return _keyword_fallback(query)

        text = content_blocks[0].get("text", "")
        # Extract JSON from response (may be wrapped in markdown code blocks)
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if not json_match:
            logger.warning("Could not extract JSON from Amazon Bedrock response: %s", text[:200])
            return _keyword_fallback(query)

        parsed = json.loads(json_match.group())
        return StructuredFilter(**parsed)

    except (json.JSONDecodeError, TypeError, KeyError) as e:
        logger.warning("Failed to parse Amazon Bedrock response: %s", e)
        return _keyword_fallback(query)
    except Exception:
        logger.warning("Amazon Bedrock API call failed", exc_info=True)
        return _keyword_fallback(query)


def _keyword_fallback(query: str) -> StructuredFilter:
    """Simple keyword-based fallback when Claude is unavailable."""
    return StructuredFilter(name_pattern=query.strip())


async def execute_search(filter_obj: StructuredFilter) -> list[dict[str, object]]:
    """Apply structured filter against cached resources in Redis."""
    cached = await cache_get_json("aws:resources:all")
    if not isinstance(cached, list):
        return []

    results: list[dict[str, object]] = []
    for item in cached:
        if not isinstance(item, dict):
            continue
        if _matches_filter(item, filter_obj):
            results.append(item)

    return results


def _matches_filter(resource: dict[str, object], f: StructuredFilter) -> bool:
    """Check if a resource matches the structured filter."""
    # Service filter
    if f.services:
        svc = str(resource.get("service", "")).lower()
        rtype = str(resource.get("resource_type", "")).lower()
        if not any(s.lower() in svc or s.lower() in rtype for s in f.services):
            return False

    # Region filter
    if f.regions:
        region = str(resource.get("region", ""))
        if region not in f.regions:
            return False

    # Health filter
    if f.health:
        status = str(resource.get("status", "unknown")).lower()
        health = str(resource.get("health_status", "unknown")).lower()
        if not any(h.lower() in status or h.lower() in health for h in f.health):
            return False

    # Tag filter
    if f.tags:
        res_tags = resource.get("tags", {})
        if not isinstance(res_tags, dict):
            return False
        for k, v in f.tags.items():
            if str(res_tags.get(k, "")).lower() != v.lower():
                return False

    # Name pattern
    if f.name_pattern:
        name = str(resource.get("name", "")).lower()
        rid = str(resource.get("resource_id", "")).lower()
        arn = str(resource.get("arn", "")).lower()
        pattern = f.name_pattern.lower()
        if pattern not in name and pattern not in rid and pattern not in arn:
            return False

    return True


async def search(query: str) -> SearchResult:
    """Full NL search: parse query, execute filter, return results."""
    # Strip control characters from query
    clean_query = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", query)

    filter_obj = await parse_query(clean_query)
    resources = await execute_search(filter_obj)

    return SearchResult(
        resources=resources,
        filter_applied=filter_obj,
        query=clean_query,
        total=len(resources),
    )
