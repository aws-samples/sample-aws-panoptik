"""Tests for capacity service: linear regression and alert logic."""

import pytest

from src.services.capacity_service import (
    days_until_threshold,
    linear_regression,
    urgency_from_days,
)
from src.models.capacity import UrgencyLevel


class TestLinearRegression:
    """Tests for the linear_regression function."""

    def test_ascending_values(self) -> None:
        """Given ascending values, slope should be positive."""
        slope, intercept = linear_regression([10.0, 20.0, 30.0, 40.0, 50.0])
        assert slope == pytest.approx(10.0, abs=0.1)
        assert intercept == pytest.approx(10.0, abs=0.1)

    def test_flat_values(self) -> None:
        """Given flat values, slope should be ~zero."""
        slope, intercept = linear_regression([50.0, 50.0, 50.0, 50.0])
        assert slope == pytest.approx(0.0, abs=0.01)
        assert intercept == pytest.approx(50.0, abs=0.01)

    def test_descending_values(self) -> None:
        """Given descending values, slope should be negative."""
        slope, intercept = linear_regression([50.0, 40.0, 30.0, 20.0, 10.0])
        assert slope == pytest.approx(-10.0, abs=0.1)
        assert intercept == pytest.approx(50.0, abs=0.1)

    def test_single_value(self) -> None:
        """Single value returns zero slope and value as intercept."""
        slope, intercept = linear_regression([42.0])
        assert slope == 0.0
        assert intercept == 42.0

    def test_two_values(self) -> None:
        """Two values computes exact line."""
        slope, intercept = linear_regression([10.0, 20.0])
        assert slope == pytest.approx(10.0, abs=0.1)
        assert intercept == pytest.approx(10.0, abs=0.1)

    def test_empty_values(self) -> None:
        """Empty list returns zeros."""
        slope, intercept = linear_regression([])
        assert slope == 0.0
        assert intercept == 0.0


class TestDaysUntilThreshold:
    """Tests for the days_until_threshold function."""

    def test_breach_detected(self) -> None:
        """When trending toward threshold, returns positive days."""
        days = days_until_threshold(
            current_value=60.0,
            slope_per_point=5.0,
            threshold=90.0,
            points_per_day=1.0,
        )
        assert days == pytest.approx(6.0, abs=0.1)

    def test_no_breach_declining(self) -> None:
        """When value needs to go up but slope is negative, no breach."""
        days = days_until_threshold(
            current_value=60.0,
            slope_per_point=-5.0,
            threshold=90.0,
            points_per_day=1.0,
        )
        assert days is None

    def test_zero_slope(self) -> None:
        """Zero slope means no breach."""
        days = days_until_threshold(
            current_value=60.0,
            slope_per_point=0.0,
            threshold=90.0,
            points_per_day=1.0,
        )
        assert days is None

    def test_already_past_threshold(self) -> None:
        """If already past threshold, returns None (negative points)."""
        days = days_until_threshold(
            current_value=95.0,
            slope_per_point=5.0,
            threshold=90.0,
            points_per_day=1.0,
        )
        assert days is None


class TestUrgencyFromDays:
    """Tests for urgency level mapping."""

    def test_critical(self) -> None:
        assert urgency_from_days(3.0) == UrgencyLevel.CRITICAL

    def test_critical_boundary(self) -> None:
        assert urgency_from_days(6.9) == UrgencyLevel.CRITICAL

    def test_warning(self) -> None:
        assert urgency_from_days(14.0) == UrgencyLevel.WARNING

    def test_warning_boundary(self) -> None:
        assert urgency_from_days(7.0) == UrgencyLevel.WARNING

    def test_info(self) -> None:
        assert urgency_from_days(60.0) == UrgencyLevel.INFO

    def test_info_boundary(self) -> None:
        assert urgency_from_days(30.0) == UrgencyLevel.INFO
