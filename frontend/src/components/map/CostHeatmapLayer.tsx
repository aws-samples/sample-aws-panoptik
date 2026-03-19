import { Source, Layer } from "react-map-gl/maplibre";
import type { LayerProps } from "react-map-gl/maplibre";
import { regionCoordinates } from "../../lib/data/regionCoordinates";
import { useCostSummary } from "../../lib/queries/costQueries";
import type { FeatureCollection, Point } from "geojson";

const COST_LAYER_ID = "cost-heatmap-layer";

const layerStyle: LayerProps = {
  id: COST_LAYER_ID,
  type: "circle",
  paint: {
    "circle-radius": ["interpolate", ["linear"], ["get", "dailyCost"], 0, 5, 100, 30, 1000, 60],
    "circle-color": [
      "interpolate",
      ["linear"],
      ["get", "dailyCost"],
      0, "#22c55e",
      50, "#eab308",
      200, "#ef4444",
    ],
    "circle-opacity": 0.6,
    "circle-stroke-width": 1,
    "circle-stroke-color": "#374151",
  },
};

export function CostHeatmapLayer() {
  const { data: costSummary } = useCostSummary();

  const byRegion = costSummary?.by_region ?? [];

  const features = byRegion
    .filter((cr) => cr.amount > 0 && regionCoordinates[cr.region])
    .map((cr) => {
      const coords = regionCoordinates[cr.region]!;
      return {
        type: "Feature" as const,
        geometry: {
          type: "Point" as const,
          coordinates: [coords.lng, coords.lat] as [number, number],
        },
        properties: {
          regionId: cr.region,
          regionName: coords.name,
          dailyCost: cr.amount,
        },
      };
    });

  const geojson: FeatureCollection<Point> = {
    type: "FeatureCollection",
    features,
  };

  return (
    <Source id="cost-heatmap" type="geojson" data={geojson}>
      <Layer {...layerStyle} />
    </Source>
  );
}

export { COST_LAYER_ID };
