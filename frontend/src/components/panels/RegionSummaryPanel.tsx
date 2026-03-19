import type { RegionResource, RegionSummary } from "../../types/region";
import { ServiceCard } from "./ServiceCard";
import { AlarmList } from "./AlarmList";
import { ResourceTable } from "./ResourceTable";
import { PanelSkeleton } from "./PanelSkeleton";

interface RegionSummaryPanelProps {
  region: RegionSummary;
  resources: RegionResource[];
  resourcesLoading: boolean;
  onBack: () => void;
}

export function RegionSummaryPanel({
  region,
  resources,
  resourcesLoading,
  onBack,
}: RegionSummaryPanelProps) {
  if (resourcesLoading && resources.length === 0) {
    return <PanelSkeleton />;
  }

  return (
    <div className="space-y-4 p-4" data-testid="region-panel">
      <div className="flex items-center gap-3">
        <button
          onClick={onBack}
          className="rounded px-2 py-1 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
          aria-label="Back to global view"
        >
          &larr; Back
        </button>
        <div>
          <h3 className="text-lg font-semibold text-foreground">
            {region.regionName}
          </h3>
          <p className="text-xs text-muted-foreground">{region.regionId}</p>
        </div>
      </div>

      <div className="grid grid-cols-[repeat(auto-fill,minmax(180px,1fr))] gap-3">
        {region.services.map((svc) => (
          <ServiceCard
            key={svc.serviceName}
            serviceName={svc.serviceName}
            resourceCount={svc.resourceCount}
            healthStatus={svc.healthStatus}
          />
        ))}
      </div>

      <AlarmList resources={resources} />

      <div>
        <h4 className="mb-2 text-sm font-medium text-foreground">Resources</h4>
        <ResourceTable resources={resources} isLoading={resourcesLoading} />
      </div>
    </div>
  );
}
