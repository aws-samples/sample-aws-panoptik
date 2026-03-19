import { describe, expect, it } from "vitest";
import { useRegionTotals } from "../../../lib/queries/regionQueries";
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
];

describe("regionQueries", () => {
  describe("useRegionTotals", () => {
    it("computes totals from region data", () => {
      const { totalRegions, totalResources, totalAlarms } =
        useRegionTotals(testRegions);
      expect(totalRegions).toBe(testRegions.length);
      expect(totalResources).toBe(
        testRegions.reduce((s, r) => s + r.resourceCount, 0),
      );
      expect(totalAlarms).toBe(
        testRegions.reduce((s, r) => s + r.alarmCount, 0),
      );
    });

    it("returns zeros for undefined input", () => {
      const { totalRegions, totalResources, totalAlarms } =
        useRegionTotals(undefined);
      expect(totalRegions).toBe(0);
      expect(totalResources).toBe(0);
      expect(totalAlarms).toBe(0);
    });
  });
});
