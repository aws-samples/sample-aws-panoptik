import { Link, useParams } from "react-router-dom";
import { useVpcGraph } from "../lib/queries/networkQueries";
import { NetworkGraphPanel } from "../components/panels/network/NetworkGraphPanel";
import { PanelSkeleton } from "../components/panels/PanelSkeleton";

export function NetworkVpcDetailPage() {
  const { vpcId } = useParams<{ vpcId: string }>();
  const decodedVpcId = vpcId ? decodeURIComponent(vpcId) : undefined;
  const { data: graph, isLoading, error, refetch } = useVpcGraph(decodedVpcId);

  if (isLoading) return <PanelSkeleton />;

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center p-16">
        <p className="text-lg text-red-400">Failed to load VPC topology</p>
        <button
          onClick={() => void refetch()}
          className="mt-3 rounded bg-muted px-4 py-2 text-sm text-foreground hover:bg-muted/80"
        >
          Retry
        </button>
      </div>
    );
  }

  return (
    <div
      className="flex h-full flex-col"
      data-testid="network-vpc-detail-page"
    >
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 border-b border-border px-4 py-2 text-sm">
        <Link to="/network" className="text-blue-400 hover:underline">
          Network
        </Link>
        <span className="text-muted-foreground">/</span>
        <span className="text-foreground">{decodedVpcId}</span>
      </div>

      {/* Graph */}
      <div className="flex-1">
        {graph && graph.nodes.length > 0 ? (
          <NetworkGraphPanel graph={graph} />
        ) : (
          <div className="flex h-full items-center justify-center">
            <p className="text-sm text-muted-foreground">
              No topology data available for this VPC.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
