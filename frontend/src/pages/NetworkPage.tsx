import { useState } from "react";
import { VpcListTable } from "../components/panels/network/VpcListTable";
import { useVpcList } from "../lib/queries/networkQueries";
import { PanelSkeleton } from "../components/panels/PanelSkeleton";

export function NetworkPage() {
  const [regionFilter, setRegionFilter] = useState("");
  const { data: vpcs, isLoading, error, refetch } = useVpcList({
    region: regionFilter || undefined,
  });

  if (isLoading) return <PanelSkeleton />;

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center p-16">
        <p className="text-lg text-red-400">Failed to load VPC data</p>
        <button
          onClick={() => void refetch()}
          className="mt-3 rounded bg-muted px-4 py-2 text-sm text-foreground hover:bg-muted/80"
        >
          Retry
        </button>
      </div>
    );
  }

  const regions = [...new Set(vpcs?.map((v) => v.region) ?? [])].sort();

  return (
    <div className="h-full overflow-auto p-6" data-testid="network-page">
      <h1 className="mb-6 text-2xl font-bold text-foreground">
        Network Topology
      </h1>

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

      {!vpcs?.length ? (
        <div className="flex flex-col items-center justify-center py-16">
          <p className="text-lg text-muted-foreground">No VPCs found</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Network topology data is collected every 5 minutes from your AWS
            accounts.
          </p>
        </div>
      ) : (
        <>
          <VpcListTable vpcs={vpcs} />
          <p className="mt-2 text-xs text-muted-foreground">
            Showing {vpcs.length} VPC{vpcs.length !== 1 ? "s" : ""}
          </p>
        </>
      )}
    </div>
  );
}
