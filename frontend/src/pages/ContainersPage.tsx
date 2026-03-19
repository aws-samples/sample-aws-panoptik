import { useState } from "react";
import { ClusterListTable } from "../components/panels/containers/ClusterListTable";
import { useEcsClusters } from "../lib/queries/containerQueries";
import { PanelSkeleton } from "../components/panels/PanelSkeleton";

export function ContainersPage() {
  const [regionFilter, setRegionFilter] = useState("");
  const { data: clusters, isLoading, error, refetch } = useEcsClusters({
    region: regionFilter || undefined,
  });

  if (isLoading) return <PanelSkeleton />;

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center p-16">
        <p className="text-lg text-red-400">Failed to load ECS clusters</p>
        <button
          onClick={() => void refetch()}
          className="mt-3 rounded bg-muted px-4 py-2 text-sm text-foreground hover:bg-muted/80"
        >
          Retry
        </button>
      </div>
    );
  }

  // Extract unique regions for filter
  const regions = [...new Set(clusters?.map((c) => c.region) ?? [])].sort();

  return (
    <div className="h-full overflow-auto p-6" data-testid="containers-page">
      <h1 className="mb-6 text-2xl font-bold text-foreground">Containers</h1>

      {/* Filters */}
      <div className="mb-4 flex gap-3">
        <select
          value={regionFilter}
          onChange={(e) => setRegionFilter(e.target.value)}
          className="rounded border border-border bg-background px-3 py-1.5 text-sm text-foreground"
          aria-label="Filter by region"
        >
          <option value="">All Regions</option>
          {regions.map((r) => (
            <option key={r} value={r}>
              {r}
            </option>
          ))}
        </select>
      </div>

      {!clusters?.length ? (
        <div className="flex flex-col items-center justify-center py-16">
          <p className="text-lg text-muted-foreground">No ECS clusters found</p>
          <p className="mt-1 text-sm text-muted-foreground">
            ECS cluster data is collected every 5 minutes from your AWS accounts.
          </p>
        </div>
      ) : (
        <>
          <ClusterListTable clusters={clusters} />
          <p className="mt-2 text-xs text-muted-foreground">
            Showing {clusters.length} cluster{clusters.length !== 1 ? "s" : ""}
          </p>
        </>
      )}
    </div>
  );
}
