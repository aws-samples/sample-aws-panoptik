import { useCallback, useEffect, useMemo, useRef } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AnimatePresence } from "motion/react";
import { MapView } from "../components/map/MapView";
import { SummaryBar } from "../components/panels/SummaryBar";
import { RegionSummaryPanel } from "../components/panels/RegionSummaryPanel";
import { DetailPanel } from "../components/panels/DetailPanel";
import { ResizablePanel } from "../components/layout/ResizablePanel";
import { DependencyGraphView } from "../components/graph/DependencyGraphView";
import { ConfigBanner } from "../components/panels/ConfigBanner";
import { TimelineSlider } from "../components/map/TimelineSlider";
import { useRegions, useRegionResources, useRegionTotals } from "../lib/queries/regionQueries";
import { useTimeTravelHistory } from "../lib/queries/timeTravelQueries";
import { useUiStore } from "../stores/uiStore";
import { regionCoordinates } from "../lib/data/regionCoordinates";
import { deserializeViewState, serializeViewState } from "../lib/deepLinks";
import type { RegionSummary } from "../types/region";

export function DashboardPage() {
  const { regionId: urlRegionId } = useParams<{ regionId: string }>();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const selectedRegion = useUiStore((s) => s.selectedRegion);
  const setSelectedRegion = useUiStore((s) => s.setSelectedRegion);
  const selectedResource = useUiStore((s) => s.selectedResource);
  const detailPanelOpen = useUiStore((s) => s.detailPanelOpen);
  const viewMode = useUiStore((s) => s.viewMode);
  const setViewMode = useUiStore((s) => s.setViewMode);
  const selectResource = useUiStore((s) => s.selectResource);
  const setDetailPanelTab = useUiStore((s) => s.setDetailPanelTab);
  const setSelectedAccountId = useUiStore((s) => s.setSelectedAccountId);

  const timelineDate = useUiStore((s) => s.timelineDate);

  const { data: regions, isLoading: regionsLoading } = useRegions();
  const { data: timeTravelData } = useTimeTravelHistory(timelineDate !== null);

  // When time-travelling, overlay historical counts onto live region data
  const effectiveRegions = useMemo((): RegionSummary[] | undefined => {
    if (timelineDate === null || !regions) return regions;
    if (!timeTravelData?.snapshots) return regions;

    const snapshot = timeTravelData.snapshots.find((s) => s.date === timelineDate);
    if (!snapshot) return regions;

    const countMap = new Map(
      snapshot.regions.map((r) => [r.region, r]),
    );

    return regions.map((region) => {
      const hist = countMap.get(region.regionId);
      if (!hist) return { ...region, resourceCount: 0, alarmCount: 0 };
      return {
        ...region,
        resourceCount: hist.resource_count,
        alarmCount: hist.alarm_count,
        healthStatus: (hist.health_status as RegionSummary["healthStatus"]) || region.healthStatus,
      };
    });
  }, [timelineDate, regions, timeTravelData]);

  const { totalRegions, totalResources, totalAlarms } = useRegionTotals(effectiveRegions);
  const { data: resources = [], isLoading: resourcesLoading } =
    useRegionResources(selectedRegion);

  // Deep link: parse URL params on mount
  useEffect(() => {
    const state = deserializeViewState(searchParams);
    if (state.viewMode) setViewMode(state.viewMode);
    if (state.selectedRegion) setSelectedRegion(state.selectedRegion);
    if (state.selectedResource) selectResource(state.selectedResource);
    if (state.detailPanelTab) setDetailPanelTab(state.detailPanelTab);
    if (state.selectedAccountId) setSelectedAccountId(state.selectedAccountId);
    // Only apply deep link on initial mount
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Deep link: sync URL on state change
  useEffect(() => {
    const params = serializeViewState({
      viewMode: useUiStore.getState().viewMode,
      selectedRegion: useUiStore.getState().selectedRegion,
      selectedResource: useUiStore.getState().selectedResource,
      detailPanelTab: useUiStore.getState().detailPanelTab,
      selectedAccountId: useUiStore.getState().selectedAccountId,
    });
    const qs = params.toString();
    if (qs) {
      window.history.replaceState(null, "", `?${qs}`);
    }
  }, [viewMode, selectedRegion, selectedResource]);

  // Sync URL param to store on mount / URL change
  useEffect(() => {
    if (urlRegionId && regionCoordinates[urlRegionId]) {
      setSelectedRegion(urlRegionId);
    } else if (urlRegionId === undefined && selectedRegion) {
      setSelectedRegion(null);
    }
  }, [urlRegionId, setSelectedRegion, selectedRegion]);

  const handleRegionClick = useCallback(
    (regionId: string) => {
      setSelectedRegion(regionId);
      navigate(`/region/${regionId}`);
    },
    [setSelectedRegion, navigate],
  );

  const handleBack = useCallback(() => {
    setSelectedRegion(null);
    navigate("/");
  }, [setSelectedRegion, navigate]);

  const regionPanelCollapsed = useUiStore((s) => s.regionPanelCollapsed);
  const toggleRegionPanelCollapsed = useUiStore((s) => s.toggleRegionPanelCollapsed);
  const regionPanelHeight = useUiStore((s) => s.regionPanelHeight);
  const setRegionPanelHeight = useUiStore((s) => s.setRegionPanelHeight);
  const regionDragRef = useRef<{ startY: number; startHeight: number } | null>(null);

  const onRegionDragStart = useCallback(
    (e: React.PointerEvent) => {
      e.preventDefault();
      regionDragRef.current = { startY: e.clientY, startHeight: regionPanelHeight };
      const onMove = (ev: PointerEvent) => {
        if (!regionDragRef.current) return;
        const delta = regionDragRef.current.startY - ev.clientY;
        setRegionPanelHeight(regionDragRef.current.startHeight + delta);
      };
      const onUp = () => {
        regionDragRef.current = null;
        document.removeEventListener("pointermove", onMove);
        document.removeEventListener("pointerup", onUp);
      };
      document.addEventListener("pointermove", onMove);
      document.addEventListener("pointerup", onUp);
    },
    [regionPanelHeight, setRegionPanelHeight],
  );

  const selectedRegionData = regions?.find((r) => r.regionId === selectedRegion);
  const selectedResourceData = resources.find((r) => r.resourceId === selectedResource);
  const isSplitView = viewMode === "split" && selectedResource;

  const mapContent = (
    <div className={isSplitView ? "flex h-full" : "h-full"}>
      <div className={isSplitView ? "h-full w-[55%]" : "h-full w-full"}>
        <MapView
          regions={effectiveRegions}
          isLoading={regionsLoading}
          onRegionClick={handleRegionClick}
        />
      </div>
      <AnimatePresence>
        {isSplitView && selectedResource && (
          <DependencyGraphView resourceId={selectedResource} />
        )}
      </AnimatePresence>
    </div>
  );

  return (
    <div className="relative grid h-full grid-rows-[auto_1fr_auto_auto] overflow-hidden">
      <ConfigBanner regions={regions} />
      <div className="relative min-h-[300px] overflow-hidden">
        {selectedResource && detailPanelOpen ? (
          <ResizablePanel
            top={mapContent}
            bottom={<DetailPanel resourceId={selectedResource} resourceType={selectedResourceData?.resourceType} />}
          />
        ) : (
          mapContent
        )}
      </div>
      <TimelineSlider />
      <SummaryBar
        totalRegions={totalRegions}
        totalResources={totalResources}
        totalAlarms={totalAlarms}
        isLoading={regionsLoading}
      />
      {selectedRegion && selectedRegionData && (
        <div className="flex flex-col overflow-hidden border-t border-border">
          {/* Drag handle */}
          <div
            onPointerDown={onRegionDragStart}
            className="flex h-1.5 shrink-0 cursor-ns-resize items-center justify-center hover:bg-muted/60"
            aria-label="Resize region panel"
          >
            <div className="h-0.5 w-8 rounded-full bg-muted-foreground/40" />
          </div>
          {/* Header bar with collapse toggle */}
          <div className="flex shrink-0 items-center justify-between border-b border-border px-4 py-1.5">
            <span className="text-sm font-semibold text-foreground">
              {selectedRegionData.regionName}
              <span className="ml-2 text-xs font-normal text-muted-foreground">{selectedRegionData.regionId}</span>
            </span>
            <div className="flex items-center gap-1">
              <button
                onClick={toggleRegionPanelCollapsed}
                className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
                aria-label={regionPanelCollapsed ? "Expand region panel" : "Minimize region panel"}
              >
                {regionPanelCollapsed ? "\u25B3" : "\u25BD"}
              </button>
              <button
                onClick={handleBack}
                className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
                aria-label="Close region panel"
              >
                &times;
              </button>
            </div>
          </div>
          {!regionPanelCollapsed && (
            <div className="overflow-auto" style={{ height: regionPanelHeight }}>
              <RegionSummaryPanel
                region={selectedRegionData}
                resources={resources}
                resourcesLoading={resourcesLoading}
                onBack={handleBack}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
