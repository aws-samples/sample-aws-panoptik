"""AWS region metadata: coordinates and display names for map plotting."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RegionInfo:
    """Metadata for an AWS region."""

    code: str
    name: str
    latitude: float
    longitude: float


REGION_METADATA: dict[str, RegionInfo] = {
    "us-east-1": RegionInfo("us-east-1", "N. Virginia", 38.9500, -77.4500),
    "us-east-2": RegionInfo("us-east-2", "Ohio", 40.4167, -83.0000),
    "us-west-1": RegionInfo("us-west-1", "N. California", 37.7833, -122.4167),
    "us-west-2": RegionInfo("us-west-2", "Oregon", 45.5200, -122.6800),
    "ca-central-1": RegionInfo("ca-central-1", "Canada", 45.5000, -73.5667),
    "ca-west-1": RegionInfo("ca-west-1", "Calgary", 51.0447, -114.0719),
    "eu-west-1": RegionInfo("eu-west-1", "Ireland", 53.3478, -6.2597),
    "eu-west-2": RegionInfo("eu-west-2", "London", 51.5074, -0.1278),
    "eu-west-3": RegionInfo("eu-west-3", "Paris", 48.8566, 2.3522),
    "eu-central-1": RegionInfo("eu-central-1", "Frankfurt", 50.1109, 8.6821),
    "eu-central-2": RegionInfo("eu-central-2", "Zurich", 47.3769, 8.5417),
    "eu-north-1": RegionInfo("eu-north-1", "Stockholm", 59.3293, 18.0686),
    "eu-south-1": RegionInfo("eu-south-1", "Milan", 45.4654, 9.1859),
    "eu-south-2": RegionInfo("eu-south-2", "Spain", 40.4168, -3.7038),
    "ap-northeast-1": RegionInfo("ap-northeast-1", "Tokyo", 35.6762, 139.6503),
    "ap-northeast-2": RegionInfo("ap-northeast-2", "Seoul", 37.5665, 126.9780),
    "ap-northeast-3": RegionInfo("ap-northeast-3", "Osaka", 34.6937, 135.5023),
    "ap-southeast-1": RegionInfo("ap-southeast-1", "Singapore", 1.3521, 103.8198),
    "ap-southeast-2": RegionInfo("ap-southeast-2", "Sydney", -33.8688, 151.2093),
    "ap-southeast-3": RegionInfo("ap-southeast-3", "Jakarta", -6.2088, 106.8456),
    "ap-southeast-4": RegionInfo("ap-southeast-4", "Melbourne", -37.8136, 144.9631),
    "ap-southeast-5": RegionInfo("ap-southeast-5", "Kuala Lumpur", 3.1390, 101.6869),
    "ap-southeast-6": RegionInfo("ap-southeast-6", "Auckland", -36.8485, 174.7633),
    "ap-southeast-7": RegionInfo("ap-southeast-7", "Bangkok", 13.7563, 100.5018),
    "ap-south-1": RegionInfo("ap-south-1", "Mumbai", 19.0760, 72.8777),
    "ap-south-2": RegionInfo("ap-south-2", "Hyderabad", 17.3850, 78.4867),
    "ap-east-1": RegionInfo("ap-east-1", "Hong Kong", 22.3193, 114.1694),
    "ap-east-2": RegionInfo("ap-east-2", "Taipei", 25.0330, 121.5654),
    "sa-east-1": RegionInfo("sa-east-1", "Sao Paulo", -23.5505, -46.6333),
    "af-south-1": RegionInfo("af-south-1", "Cape Town", -33.9249, 18.4241),
    "me-south-1": RegionInfo("me-south-1", "Bahrain", 26.2285, 50.5860),
    "me-central-1": RegionInfo("me-central-1", "UAE", 24.4539, 54.3773),
    "mx-central-1": RegionInfo("mx-central-1", "Queretaro", 20.5888, -100.3899),
    "il-central-1": RegionInfo("il-central-1", "Tel Aviv", 32.0853, 34.7818),
}


def get_region_info(region_code: str) -> RegionInfo | None:
    """Get metadata for a region by its code."""
    return REGION_METADATA.get(region_code)


def get_all_region_codes() -> list[str]:
    """Get all known region codes."""
    return list(REGION_METADATA.keys())
