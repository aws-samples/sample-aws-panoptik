"""Amazon Bedrock Claude integration for incident root cause hypothesis generation."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import uuid
from datetime import UTC, datetime

import boto3

from src.config import settings
from src.models.incident import (
    HypothesisConfidence,
    Incident,
    IncidentHypothesis,
)
from src.services.cache_service import cache_set_json
from src.services.incident_service import get_incident

logger = logging.getLogger(__name__)

HYPOTHESIS_STALE_SECONDS = 900  # D3: 15 minutes

SYSTEM_PROMPT = """You are an AWS incident analysis engine. Given correlated signals \
(alarms, metrics, security findings), generate root cause hypotheses.

Output ONLY valid JSON with this schema:
{
  "hypotheses": [
    {
      "title": "Brief root cause title",
      "confidence": "HIGH" | "MEDIUM" | "LOW",
      "explanation": "Detailed explanation of why this could be the root cause",
      "evidence": ["Evidence point 1", "Evidence point 2"],
      "investigation_steps": ["Step 1: ...", "Step 2: ..."]
    }
  ]
}

Rules:
- Generate 1-3 hypotheses ranked by confidence
- Base hypotheses on the correlated alarm patterns and affected resources
- Suggest concrete AWS investigation steps (e.g., specific CloudWatch metrics, logs to check)
- Output JSON only, no explanations"""


def _get_bedrock_client() -> boto3.client:
    """Get an Amazon Bedrock runtime client."""
    return boto3.client("bedrock-runtime", region_name=settings.bedrock_region)


def _is_stale(incident: Incident) -> bool:
    """D3: Check if hypotheses need regeneration."""
    if incident.hypotheses_generated_at is None:
        return True
    elapsed = (datetime.now(UTC) - incident.hypotheses_generated_at).total_seconds()
    return elapsed > HYPOTHESIS_STALE_SECONDS


def _build_user_prompt(incident: Incident) -> str:
    """Build the user message from incident data."""
    events_summary = []
    for event in incident.timeline[:20]:  # Limit to avoid token overflow
        events_summary.append({
            "type": event.event_type,
            "source": event.source,
            "description": event.description,
            "resource_id": event.resource_id,
            "timestamp": str(event.timestamp),
        })

    return json.dumps({
        "incident_title": incident.title,
        "severity": incident.severity.value,
        "affected_resources": incident.affected_resources[:20],
        "regions": incident.regions,
        "account_id": incident.account_id,
        "events": events_summary,
    }, indent=2)


def _fallback_hypotheses() -> list[IncidentHypothesis]:
    """Return a generic hypothesis when Amazon Bedrock is unavailable."""
    return [
        IncidentHypothesis(
            id=str(uuid.uuid4()),
            title="AI analysis temporarily unavailable",
            confidence=HypothesisConfidence.LOW,
            explanation="The AI analysis service is currently unavailable. "
            "Please review the correlated alarms and timeline manually.",
            evidence=["Automated analysis could not be performed"],
            investigation_steps=[
                "Review the correlated alarms in the timeline",
                "Check CloudWatch metrics for affected resources",
                "Review CloudTrail for recent changes",
                "Check Security Hub for related findings",
            ],
        )
    ]


async def generate_hypotheses(incident_id: str) -> list[IncidentHypothesis]:
    """Generate or return cached hypotheses for an incident (D3)."""
    incident = await get_incident(incident_id)
    if incident is None:
        return []

    # D3: Return cached hypotheses if fresh
    if not _is_stale(incident) and incident.hypotheses:
        return incident.hypotheses

    try:
        client = _get_bedrock_client()
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": _build_user_prompt(incident)}],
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
            logger.warning("Amazon Bedrock returned empty content for incident %s", incident_id)
            return _fallback_hypotheses()

        text = content_blocks[0].get("text", "")
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if not json_match:
            logger.warning("Could not extract JSON from Amazon Bedrock response: %s", text[:200])
            return _fallback_hypotheses()

        parsed = json.loads(json_match.group())
        raw_hypotheses = parsed.get("hypotheses", [])

        hypotheses: list[IncidentHypothesis] = []
        for h in raw_hypotheses:
            hypotheses.append(
                IncidentHypothesis(
                    id=str(uuid.uuid4()),
                    title=h.get("title", "Unknown"),
                    confidence=HypothesisConfidence(h.get("confidence", "LOW")),
                    explanation=h.get("explanation", ""),
                    evidence=h.get("evidence", []),
                    investigation_steps=h.get("investigation_steps", []),
                )
            )

        # D3: Cache hypotheses on the incident object
        incident.hypotheses = hypotheses
        incident.hypotheses_generated_at = datetime.now(UTC)
        await cache_set_json(
            f"incident:{incident_id}",
            incident.model_dump(),
            ttl=settings.incident_ttl,
        )

        return hypotheses

    except (json.JSONDecodeError, TypeError, KeyError) as e:
        logger.warning("Failed to parse Amazon Bedrock response for incident %s: %s", incident_id, e)
        return _fallback_hypotheses()
    except Exception:
        logger.warning("Amazon Bedrock API call failed for incident %s", incident_id, exc_info=True)
        return _fallback_hypotheses()
