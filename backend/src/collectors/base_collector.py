"""Base collector: error handling, pagination, region enumeration."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from src.services.account_service import get_enabled_accounts
from src.utils.aws_client import get_client
from src.utils.region_metadata import get_all_region_codes

logger = logging.getLogger(__name__)

# Regions that are opt-in and may raise AccessDeniedException
_OPT_IN_ERRORS = (
    "AccessDeniedException",
    "AuthFailure",
    "UnauthorizedAccess",
    "InvalidClientTokenId",
    "UnrecognizedClientException",
)


class BaseCollector:
    """Base class for AWS data collectors."""

    async def get_client_for_region(
        self, service: str, account_id: str, region: str,
        role_arn: str, external_id: str,
    ) -> Any:
        """Get a boto3 client, handling opt-in region errors."""
        try:
            return await get_client(
                service, account_id, region, role_arn, external_id
            )
        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            if error_code in _OPT_IN_ERRORS:
                logger.warning(
                    "Region %s not accessible for account %s: %s",
                    region, account_id, error_code,
                )
                return None
            raise

    async def paginate_sync_call(
        self,
        client: Any,
        method_name: str,
        result_key: str,
        token_key: str = "NextToken",
        token_param: str = "NextToken",
        max_pages: int = 100,
        **kwargs: Any,
    ) -> list[Any]:
        """Paginate a boto3 API call using NextToken pattern.

        Wraps synchronous boto3 calls with asyncio.to_thread.
        """
        all_results: list[Any] = []
        next_token: str | None = None
        method = getattr(client, method_name)

        for _ in range(max_pages):
            call_kwargs = dict(kwargs)
            if next_token is not None:
                call_kwargs[token_param] = next_token

            response = await asyncio.to_thread(method, **call_kwargs)
            items = response.get(result_key, [])
            all_results.extend(items)

            next_token = response.get(token_key)
            if not next_token:
                break

        return all_results

    def get_regions(self) -> list[str]:
        """Get all known region codes for enumeration."""
        return get_all_region_codes()

    def get_accounts(self) -> list[dict[str, str]]:
        """Get enabled accounts as dicts for iteration."""
        return [
            {
                "account_id": a.account_id,
                "role_arn": a.role_arn,
                "external_id": a.external_id,
            }
            for a in get_enabled_accounts()
        ]

    async def collect_all_regions(
        self,
        service: str,
        account_id: str,
        role_arn: str,
        external_id: str,
        collect_fn: Any,
    ) -> dict[str, Any]:
        """Run a collection function across all regions for an account.

        collect_fn signature: async (client, region, account_id) -> Any
        Returns dict of region -> result (skips failed regions).
        """
        results: dict[str, Any] = {}
        regions = self.get_regions()

        for region in regions:
            try:
                client = await self.get_client_for_region(
                    service, account_id, region, role_arn, external_id
                )
                if client is None:
                    continue
                result = await collect_fn(client, region, account_id)
                results[region] = result
            except Exception as e:
                error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
                if error_code in _OPT_IN_ERRORS:
                    logger.warning(
                        "Skipping region %s for account %s: %s",
                        region, account_id, error_code,
                    )
                else:
                    logger.error(
                        "Error collecting from %s in region %s: %s",
                        account_id, region, e, exc_info=True,
                    )

        return results
