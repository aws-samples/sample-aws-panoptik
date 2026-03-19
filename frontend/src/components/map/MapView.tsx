import { useCallback, useRef, useState } from "react";
import Map, { type MapRef, type MapLayerMouseEvent } from "react-map-gl/maplibre";
import { useQueryClient } from "@tanstack/react-query";
import "maplibre-gl/dist/maplibre-gl.css";
import type { RegionSummary } from "../../types/region";
import type { TooltipData } from "../../types/map";
import { regionCoordinates } from "../../lib/data/regionCoordinates";
import { prefetchRegionResources } from "../../lib/queries/regionQueries";
import { useUiStore } from "../../stores/uiStore";
import { RegionMarkers, LAYER_ID } from "./RegionMarkers";
import { RegionTooltip } from "./RegionTooltip";
import { MapControls } from "./MapControls";
import { MapSkeleton } from "./MapSkeleton";
import { CostHeatmapLayer, COST_LAYER_ID } from "./CostHeatmapLayer";
import { SecurityHeatmapLayer, SECURITY_LAYER_ID } from "./SecurityHeatmapLayer";
import { useSecuritySummary } from "../../lib/queries/securityQueries";

const TILE_STYLE = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json";
const INITIAL_VIEW = { longitude: 15, latitude: 20, zoom: 1.5 };

interface MapViewProps {
  regions: RegionSummary[] | undefined;
  isLoading: boolean;
  onRegionClick: (regionId: string) => void;
}

export function MapView({ regions, isLoading, onRegionClick }: MapViewProps) {
  const mapRef = useRef<MapRef>(null);
  const queryClient = useQueryClient();
  const [tooltip, setTooltip] = useState<TooltipData | null>(null);
  const [mapLoaded, setMapLoaded] = useState(false);
  const hoverTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const costOverlayEnabled = useUiStore((s) => s.costOverlayEnabled);
  const securityOverlayEnabled = useUiStore((s) => s.securityOverlayEnabled);
  const { data: securitySummary } = useSecuritySummary();

  const handleMouseEnter = useCallback(
    (e: MapLayerMouseEvent) => {
      const feature = e.features?.[0];
      if (!feature?.properties) return;

      const props = feature.properties;
      const coords = regionCoordinates[props.regionId as string];
      if (!coords) return;

      if (mapRef.current) {
        mapRef.current.getCanvas().style.cursor = "pointer";
      }

      const layerId = feature.layer?.id;
      setTooltip({
        regionName: props.regionName as string,
        resourceCount: (props.resourceCount as number) ?? 0,
        alarmCount: (props.alarmCount as number) ?? 0,
        longitude: coords.lng,
        latitude: coords.lat,
        dailyCost: layerId === COST_LAYER_ID ? (props.dailyCost as number) : undefined,
        findingCount: layerId === SECURITY_LAYER_ID ? (props.findingCount as number) : undefined,
      });

      // Pre-fetch after 200ms hover (L16)
      hoverTimerRef.current = setTimeout(() => {
        prefetchRegionResources(queryClient, props.regionId as string);
      }, 200);
    },
    [queryClient],
  );

  const handleMouseLeave = useCallback(() => {
    setTooltip(null);
    if (mapRef.current) {
      mapRef.current.getCanvas().style.cursor = "";
    }
    if (hoverTimerRef.current) {
      clearTimeout(hoverTimerRef.current);
      hoverTimerRef.current = null;
    }
  }, []);

  const handleClick = useCallback(
    (e: MapLayerMouseEvent) => {
      const feature = e.features?.[0];
      if (!feature?.properties) return;

      const regionId = feature.properties.regionId as string;
      const coords = regionCoordinates[regionId];
      if (coords && mapRef.current) {
        mapRef.current.flyTo({
          center: [coords.lng, coords.lat],
          zoom: 5,
          duration: 1200,
        });
      }
      onRegionClick(regionId);
    },
    [onRegionClick],
  );

  const handleResetView = useCallback(() => {
    mapRef.current?.flyTo({
      center: [INITIAL_VIEW.longitude, INITIAL_VIEW.latitude],
      zoom: INITIAL_VIEW.zoom,
      duration: 1000,
    });
  }, []);

  if (isLoading && !regions) {
    return <MapSkeleton />;
  }

  const interactiveLayerIds = costOverlayEnabled
    ? [LAYER_ID, COST_LAYER_ID]
    : securityOverlayEnabled
      ? [LAYER_ID, SECURITY_LAYER_ID]
      : [LAYER_ID];

  return (
    <div className="relative h-full w-full" data-testid="map-container">
      <Map
        ref={mapRef}
        initialViewState={INITIAL_VIEW}
        mapStyle={TILE_STYLE}
        style={{ width: "100%", height: "100%" }}
        renderWorldCopies={false}
        interactiveLayerIds={interactiveLayerIds}
        onMouseEnter={handleMouseEnter}
        onMouseLeave={handleMouseLeave}
        onClick={handleClick}
        onLoad={() => setMapLoaded(true)}
      >
        {mapLoaded && regions && <RegionMarkers regions={regions} />}
        {mapLoaded && costOverlayEnabled && (
          <CostHeatmapLayer />
        )}
        {mapLoaded && securityOverlayEnabled && securitySummary?.by_region && (
          <SecurityHeatmapLayer byRegion={securitySummary.by_region} />
        )}
        {tooltip && (
          <RegionTooltip data={tooltip} onClose={() => setTooltip(null)} />
        )}
        <MapControls onResetView={handleResetView} />
      </Map>
    </div>
  );
}
