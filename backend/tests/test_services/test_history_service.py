"""Tests for history service."""

import pytest

from src.models.history import ResourceSnapshot
from src.services.history_service import HistoryService, _deep_diff


def test_deep_diff_no_changes() -> None:
    """Test diff with identical configs."""
    a = {"key": "value", "nested": {"x": 1}}
    b = {"key": "value", "nested": {"x": 1}}
    diffs = _deep_diff(a, b)
    assert diffs == []


def test_deep_diff_changed_value() -> None:
    """Test diff with changed value."""
    a = {"key": "old"}
    b = {"key": "new"}
    diffs = _deep_diff(a, b)
    assert len(diffs) == 1
    assert diffs[0].field == "key"
    assert diffs[0].before == "old"
    assert diffs[0].after == "new"


def test_deep_diff_added_field() -> None:
    """Test diff with added field."""
    a: dict[str, object] = {"key": "value"}
    b: dict[str, object] = {"key": "value", "new_key": "new_value"}
    diffs = _deep_diff(a, b)
    assert len(diffs) == 1
    assert diffs[0].field == "new_key"
    assert diffs[0].before is None
    assert diffs[0].after == "new_value"


def test_deep_diff_removed_field() -> None:
    """Test diff with removed field."""
    a: dict[str, object] = {"key": "value", "removed": "gone"}
    b: dict[str, object] = {"key": "value"}
    diffs = _deep_diff(a, b)
    assert len(diffs) == 1
    assert diffs[0].field == "removed"
    assert diffs[0].before == "gone"
    assert diffs[0].after is None


def test_deep_diff_nested() -> None:
    """Test diff with nested changes."""
    a: dict[str, object] = {"nested": {"a": 1, "b": 2}}
    b: dict[str, object] = {"nested": {"a": 1, "b": 3}}
    diffs = _deep_diff(a, b)
    assert len(diffs) == 1
    assert diffs[0].field == "nested.b"
    assert diffs[0].before == 2
    assert diffs[0].after == 3


def test_diff_snapshots() -> None:
    """Test HistoryService.diff_snapshots."""
    service = HistoryService()
    snap_a = ResourceSnapshot(
        timestamp="2024-01-01T00:00:00Z",
        configuration={"size": "t3.micro", "state": "running"},
        resource_type="AWS::EC2::Instance",
        resource_id="i-001",
    )
    snap_b = ResourceSnapshot(
        timestamp="2024-02-01T00:00:00Z",
        configuration={"size": "t3.medium", "state": "running"},
        resource_type="AWS::EC2::Instance",
        resource_id="i-001",
    )
    diff = service.diff_snapshots(snap_a, snap_b)
    assert diff.timestamp_a == "2024-01-01T00:00:00Z"
    assert diff.timestamp_b == "2024-02-01T00:00:00Z"
    assert len(diff.diffs) == 1
    assert diff.diffs[0].field == "size"
