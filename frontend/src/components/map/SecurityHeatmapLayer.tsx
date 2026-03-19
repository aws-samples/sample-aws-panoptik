import { Source, Layer } from "react-map-gl/maplibre";
import type { LayerProps } from "react-map-gl/maplibre";
import { regionCoordinates } from "../../lib/data/regionCoordinates";
import type { FeatureCollection, Point } from "geojson";

interface SecurityHeatmapLayerProps {
  byRegion: Record<string, number>;
}

const SECURITY_LAYER_ID = "security-heatmap-layer";

const layerStyle: LayerProps = {
  id: SECURITY_LAYER_ID,
  type: "circle",
  paint: {
    "circle-radius": [
      "interpolate",
      ["linear"],
      ["get", "findingCount"],
      0, 5,
      10, 20,
      50, 40,
      100, 60,
    ],
    "circle-color": [
      "interpolate",
      ["linear"],
      ["get", "maxSeverity"],
      0, "#22c55e",  // green (no findings)
      1, "#3b82f6",  // blue (LOW)
      2, "#eab308",  // yellow (MEDIUM)
      3, "#f97316",  // orange (HIGH)
      4, "#ef4444",  // red (CRITICAL)
    ],
    "circle-opacity": 0.6,
    "circle-stroke-width": 1,
    "circle-stroke-color": "#374151",
  },
};

export function SecurityHeatmapLayer({ byRegion }: SecurityHeatmapLayerProps) {
  const features = Object.entries(byRegion)
    .filter(([regionId, count]) => count > 0 && regionCoordinates[regionId])
    .map(([regionId, count]) => {
      const coords = regionCoordinates[regionId]!;
      // Approximate severity from count density
      const maxSeverity = count >= 20 ? 4 : count >= 10 ? 3 : count >= 5 ? 2 : 1;
      return {
        type: "Feature" as const,
        geometry: {
          type: "Point" as const,
          coordinates: [coords.lng, coords.lat] as [number, number],
        },
        properties: {
          regionId,
          regionName: coords.name,
          findingCount: count,
          maxSeverity,
        },
      };
    });

  const geojson: FeatureCollection<Point> = {
    type: "FeatureCollection",
    features,
  };

  return (
    <Source id="security-heatmap" type="geojson" data={geojson}>
      <Layer {...layerStyle} />
    </Source>
  );
}

export { SECURITY_LAYER_ID };
