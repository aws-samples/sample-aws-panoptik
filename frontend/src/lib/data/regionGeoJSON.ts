import type { RegionSummary } from "../../types/region";
import { regionCoordinates } from "./regionCoordinates";

export interface RegionFeatureProperties {
  regionId: string;
  regionName: string;
  resourceCount: number;
  alarmCount: number;
  healthStatus: string;
}

export function buildGeoJSON(regions: RegionSummary[]) {
  return {
    type: "FeatureCollection" as const,
    features: regions
      .filter((r) => regionCoordinates[r.regionId])
      .map((r) => {
        const coords = regionCoordinates[r.regionId];
        return {
          type: "Feature" as const,
          geometry: {
            type: "Point" as const,
            coordinates: [coords.lng, coords.lat] as [number, number],
          },
          properties: {
            regionId: r.regionId,
            regionName: r.regionName,
            resourceCount: r.resourceCount,
            alarmCount: r.alarmCount,
            healthStatus: r.healthStatus,
          } satisfies RegionFeatureProperties,
        };
      }),
  };
}
