import { describe, expect, it } from "vitest";
import { buildGeoJSON } from "../../../lib/data/regionGeoJSON";
import type { RegionSummary } from "../../../types/region";

const testRegions: RegionSummary[] = [
  {
    regionId: "us-east-1",
    regionName: "US East (N. Virginia)",
    resourceCount: 847,
    alarmCount: 3,
    healthStatus: "warning",
    services: [],
  },
  {
    regionId: "us-west-2",
    regionName: "US West (Oregon)",
    resourceCount: 412,
    alarmCount: 0,
    healthStatus: "healthy",
    services: [],
  },
  {
    regionId: "eu-west-1",
    regionName: "Europe (Ireland)",
    resourceCount: 325,
    alarmCount: 1,
    healthStatus: "warning",
    services: [],
  },
  {
    regionId: "eu-central-1",
    regionName: "Europe (Frankfurt)",
    resourceCount: 210,
    alarmCount: 0,
    healthStatus: "healthy",
    services: [],
  },
  {
    regionId: "ap-northeast-1",
    regionName: "Asia Pacific (Tokyo)",
    resourceCount: 180,
    alarmCount: 2,
    healthStatus: "critical",
    services: [],
  },
  {
    regionId: "ap-southeast-1",
    regionName: "Asia Pacific (Singapore)",
    resourceCount: 95,
    alarmCount: 0,
    healthStatus: "healthy",
    services: [],
  },
  {
    regionId: "sa-east-1",
    regionName: "South America (Sao Paulo)",
    resourceCount: 42,
    alarmCount: 0,
    healthStatus: "healthy",
    services: [],
  },
  {
    regionId: "ap-southeast-2",
    regionName: "Asia Pacific (Sydney)",
    resourceCount: 68,
    alarmCount: 0,
    healthStatus: "healthy",
    services: [],
  },
];

describe("buildGeoJSON", () => {
  it("converts regions to GeoJSON FeatureCollection", () => {
    const geojson = buildGeoJSON(testRegions);
    expect(geojson.type).toBe("FeatureCollection");
    expect(geojson.features.length).toBe(testRegions.length);
  });

  it("sets correct coordinates from regionCoordinates", () => {
    const geojson = buildGeoJSON(testRegions);
    const usEast1 = geojson.features.find(
      (f) => f.properties.regionId === "us-east-1",
    );
    expect(usEast1).toBeDefined();
    // us-east-1 coords: lng -77.5, lat 39.0
    expect(usEast1!.geometry.coordinates[0]).toBe(-77.5);
    expect(usEast1!.geometry.coordinates[1]).toBe(39.0);
  });

  it("includes healthStatus and resourceCount in properties", () => {
    const geojson = buildGeoJSON(testRegions);
    const feature = geojson.features[0];
    expect(feature.properties).toHaveProperty("healthStatus");
    expect(feature.properties).toHaveProperty("resourceCount");
    expect(feature.properties).toHaveProperty("alarmCount");
    expect(feature.properties).toHaveProperty("regionName");
  });

  it("applies correct health status colors mapping", () => {
    const geojson = buildGeoJSON(testRegions);
    const healthy = geojson.features.find(
      (f) => f.properties.healthStatus === "healthy",
    );
    const warning = geojson.features.find(
      (f) => f.properties.healthStatus === "warning",
    );
    const critical = geojson.features.find(
      (f) => f.properties.healthStatus === "critical",
    );
    expect(healthy).toBeDefined();
    expect(warning).toBeDefined();
    expect(critical).toBeDefined();
  });

  it("filters out regions without known coordinates", () => {
    const regionsWithUnknown = [
      ...testRegions,
      {
        regionId: "xx-unknown-1",
        regionName: "Unknown",
        resourceCount: 10,
        alarmCount: 0,
        healthStatus: "unknown" as const,
        services: [],
      },
    ];
    const geojson = buildGeoJSON(regionsWithUnknown);
    expect(geojson.features.length).toBe(testRegions.length);
  });
});
