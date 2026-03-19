"""Tests for region metadata: coordinate completeness, known regions."""

from src.utils.region_metadata import (
    REGION_METADATA,
    get_all_region_codes,
    get_region_info,
)

# Minimum set of regions that must always be present
_REQUIRED_REGIONS = [
    "us-east-1", "us-east-2", "us-west-1", "us-west-2",
    "eu-west-1", "eu-central-1", "ap-northeast-1", "ap-southeast-1",
]


def test_region_metadata_has_minimum_regions() -> None:
    """Test that at least 25 regions are defined."""
    assert len(REGION_METADATA) >= 25


def test_required_regions_present() -> None:
    """Test that key commercial regions are all present."""
    for region in _REQUIRED_REGIONS:
        assert region in REGION_METADATA, f"Missing required region: {region}"


def test_all_regions_have_valid_coordinates() -> None:
    """Test that all regions have valid lat/lng values."""
    for code, info in REGION_METADATA.items():
        assert -90 <= info.latitude <= 90, f"Invalid latitude for {code}"
        assert -180 <= info.longitude <= 180, f"Invalid longitude for {code}"


def test_all_regions_have_names() -> None:
    """Test that all regions have non-empty display names."""
    for code, info in REGION_METADATA.items():
        assert info.name, f"Missing name for {code}"
        assert info.code == code


def test_get_region_info_known() -> None:
    """Test get_region_info returns data for a known region."""
    info = get_region_info("us-east-1")
    assert info is not None
    assert info.name == "N. Virginia"
    assert info.latitude == 38.95


def test_get_region_info_unknown() -> None:
    """Test get_region_info returns None for unknown region."""
    info = get_region_info("xx-unknown-1")
    assert info is None


def test_get_all_region_codes() -> None:
    """Test get_all_region_codes returns all region codes."""
    codes = get_all_region_codes()
    assert len(codes) == len(REGION_METADATA)
    for code in _REQUIRED_REGIONS:
        assert code in codes
