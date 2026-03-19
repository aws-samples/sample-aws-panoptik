import { Layer, Source } from "react-map-gl/maplibre";
import type { RegionSummary } from "../../types/region";
import { buildGeoJSON } from "../../lib/data/regionGeoJSON";

export const LAYER_ID = "region-markers";

interface RegionMarkersProps {
  regions: RegionSummary[];
}

export function RegionMarkers({ regions }: RegionMarkersProps) {
  const geojson = buildGeoJSON(regions);

  return (
    <Source id="regions" type="geojson" data={geojson}>
      <Layer
        id={LAYER_ID}
        type="circle"
        paint={{
          "circle-radius": [
            "interpolate",
            ["linear"],
            ["get", "resourceCount"],
            0, 6,
            100, 12,
            500, 20,
            1000, 28,
          ],
          "circle-color": [
            "match",
            ["get", "healthStatus"],
            "healthy", "#22c55e",
            "warning", "#eab308",
            "critical", "#ef4444",
            "#6b7280",
          ],
          "circle-stroke-width": 2,
          "circle-stroke-color": "rgba(255, 255, 255, 0.3)",
          "circle-opacity": 0.85,
        }}
      />
    </Source>
  );
}
