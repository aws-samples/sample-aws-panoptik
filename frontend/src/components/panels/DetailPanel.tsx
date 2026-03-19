import { AnimatePresence, motion } from "motion/react";
import { useUiStore } from "../../stores/uiStore";
import type { DetailTab } from "../../types";
import { MetricsTab } from "./detail/MetricsTab";
import { LogsTab } from "./detail/LogsTab";
import { ActivityTab } from "./detail/ActivityTab";
import { CostTab } from "./detail/CostTab";
import { SecurityTab } from "./detail/SecurityTab";
import { DependenciesTab } from "./detail/DependenciesTab";
import { BlastRadiusTab } from "./detail/BlastRadiusTab";
import { HistoryTab } from "./detail/HistoryTab";
import { DriftTab } from "./detail/DriftTab";
import { AnnotationsPanel } from "./detail/AnnotationsPanel";
import { TagBar } from "./detail/TagBar";
import { ConsoleLink } from "./detail/ConsoleLink";
import { cn } from "../../lib/utils";

const TABS: { key: DetailTab; label: string }[] = [
  { key: "metrics", label: "Metrics" },
  { key: "logs", label: "Logs" },
  { key: "activity", label: "Activity" },
  { key: "cost", label: "Cost" },
  { key: "security", label: "Security" },
  { key: "dependencies", label: "Dependencies" },
  { key: "blast-radius", label: "Blast Radius" },
  { key: "history", label: "History" },
  { key: "drift", label: "Drift" },
];

interface DetailPanelProps {
  resourceId: string;
  resourceName?: string;
  resourceType?: string;
  region?: string;
  tags?: Record<string, string>;
}

export function DetailPanel({
  resourceId,
  resourceName = "",
  resourceType = "",
  region = "",
  tags = {},
}: DetailPanelProps) {
  const isOpen = useUiStore((s) => s.detailPanelOpen);
  const isFullscreen = useUiStore((s) => s.detailPanelFullscreen);
  const isCollapsed = useUiStore((s) => s.detailPanelCollapsed);
  const activeTab = useUiStore((s) => s.detailPanelTab);
  const setTab = useUiStore((s) => s.setDetailPanelTab);
  const closePanel = useUiStore((s) => s.closeDetailPanel);
  const toggleFullscreen = useUiStore((s) => s.toggleDetailPanelFullscreen);
  const toggleCollapsed = useUiStore((s) => s.toggleDetailPanelCollapsed);

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: isFullscreen ? "100vh" : "auto", opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          transition={{ duration: 0.25, ease: "easeInOut" }}
          className="z-20 flex flex-col overflow-hidden border-t border-border bg-background/95 backdrop-blur"
          style={isFullscreen ? { position: "fixed", inset: 0, zIndex: 50 } : undefined}
          data-testid="detail-panel"
        >
          <div className="flex shrink-0 items-center justify-between border-b border-border px-4 py-2">
            <div className="flex items-center gap-3">
              <h2 className="text-sm font-semibold text-foreground">
                {resourceName || resourceId}
              </h2>
              {resourceType && (
                <span className="text-xs text-muted-foreground">{resourceType}</span>
              )}
              {region && resourceType && (
                <ConsoleLink
                  resourceType={resourceType}
                  resourceId={resourceId}
                  resourceName={resourceName}
                  region={region}
                />
              )}
            </div>
            <div className="flex items-center gap-1">
              <button
                onClick={toggleCollapsed}
                className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
                aria-label={isCollapsed ? "Expand detail panel" : "Minimize detail panel"}
              >
                {isCollapsed ? "\u25B3" : "\u25BD"}
              </button>
              <button
                onClick={toggleFullscreen}
                className="rounded p-1 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
                aria-label={isFullscreen ? "Exit fullscreen" : "Fullscreen"}
                title={isFullscreen ? "Exit fullscreen" : "Fullscreen"}
              >
                {isFullscreen ? "\u2B07" : "\u2922"}
              </button>
              <button
                onClick={closePanel}
                className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
                aria-label="Close detail panel"
              >
                &times;
              </button>
            </div>
          </div>

          {!isCollapsed && (
            <>
              {Object.keys(tags).length > 0 && (
                <div className="shrink-0 border-b border-border px-4 py-1.5">
                  <TagBar tags={tags} />
                </div>
              )}

              <div className="flex shrink-0 border-b border-border">
                {TABS.map((tab) => (
                  <button
                    key={tab.key}
                    onClick={() => setTab(tab.key)}
                    className={cn(
                      "px-4 py-2 text-xs font-medium transition-colors",
                      activeTab === tab.key
                        ? "border-b-2 border-primary text-foreground"
                        : "text-muted-foreground hover:text-foreground",
                    )}
                    role="tab"
                    aria-selected={activeTab === tab.key}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              <div className="min-h-0 flex-1 overflow-auto">
                {activeTab === "metrics" && <MetricsTab resourceId={resourceId} />}
                {activeTab === "logs" && (
                  <LogsTab
                    resourceId={resourceId}
                    resourceType={resourceType}
                    resourceName={resourceName}
                  />
                )}
                {activeTab === "activity" && <ActivityTab resourceId={resourceId} />}
                {activeTab === "cost" && <CostTab resourceType={resourceType} />}
                {activeTab === "security" && <SecurityTab resourceId={resourceId} />}
                {activeTab === "dependencies" && <DependenciesTab resourceId={resourceId} />}
                {activeTab === "blast-radius" && <BlastRadiusTab resourceId={resourceId} />}
                {activeTab === "history" && <HistoryTab resourceId={resourceId} />}
                {activeTab === "drift" && <DriftTab resourceId={resourceId} />}
              </div>

              <AnnotationsPanel resourceId={resourceId} />
            </>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  );
}
