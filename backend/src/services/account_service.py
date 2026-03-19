"""Account service: load monitored accounts from JSON config file.

Dev mode uses a local JSON config file. Production will use DynamoDB (Phase 4).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from src.config import settings
from src.models.account import MonitoredAccount

logger = logging.getLogger(__name__)

_accounts_cache: list[MonitoredAccount] | None = None


def _load_accounts_from_file(config_path: str) -> list[MonitoredAccount]:
    """Load account configuration from a JSON file."""
    path = Path(config_path)
    if not path.is_absolute():
        # Resolve relative to the backend directory
        path = Path(__file__).resolve().parent.parent.parent / config_path

    if not path.exists():
        logger.warning("Accounts config file not found: %s", path)
        return []

    with open(path) as f:
        data = json.load(f)

    accounts = [MonitoredAccount.model_validate(item) for item in data]
    logger.info("Loaded %d account(s) from %s", len(accounts), path)
    return accounts


def get_monitored_accounts() -> list[MonitoredAccount]:
    """Get the list of monitored accounts.

    Loads from JSON config (dev) on first call and caches.
    TODO: Phase 4 will add DynamoDB loader for production.
    """
    global _accounts_cache  # noqa: PLW0603
    if _accounts_cache is None:
        _accounts_cache = _load_accounts_from_file(settings.accounts_config_path)
    return _accounts_cache


def get_enabled_accounts() -> list[MonitoredAccount]:
    """Get only enabled accounts."""
    return [a for a in get_monitored_accounts() if a.enabled]


def clear_accounts_cache() -> None:
    """Clear the accounts cache (for testing)."""
    global _accounts_cache  # noqa: PLW0603
    _accounts_cache = None
