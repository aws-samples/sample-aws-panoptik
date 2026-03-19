import { useNavigate } from "react-router-dom";
import { HealthBadge } from "./HealthBadge";
import type { EcsClusterSummary } from "../../../types/container";

interface Props {
  clusters: EcsClusterSummary[];
}

export function ClusterListTable({ clusters }: Props) {
  const navigate = useNavigate();

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left text-muted-foreground">
            <th className="px-3 py-2">Cluster</th>
            <th className="px-3 py-2">Region</th>
            <th className="px-3 py-2">Status</th>
            <th className="px-3 py-2">Services</th>
            <th className="px-3 py-2">Running Tasks</th>
            <th className="px-3 py-2">Pending Tasks</th>
          </tr>
        </thead>
        <tbody>
          {clusters.map((cluster) => (
            <tr
              key={cluster.cluster_arn}
              onClick={() =>
                navigate(
                  `/containers/${encodeURIComponent(cluster.cluster_arn)}`
                )
              }
              className="cursor-pointer border-b border-border/50 hover:bg-muted/50"
              data-testid="cluster-row"
            >
              <td className="px-3 py-2 font-medium text-foreground">
                {cluster.cluster_name}
              </td>
              <td className="px-3 py-2 text-muted-foreground">
                {cluster.region}
              </td>
              <td className="px-3 py-2">
                <HealthBadge status={cluster.status} />
              </td>
              <td className="px-3 py-2 text-muted-foreground">
                {cluster.active_services_count}
              </td>
              <td className="px-3 py-2 text-muted-foreground">
                {cluster.running_tasks_count}
              </td>
              <td className="px-3 py-2 text-muted-foreground">
                {cluster.pending_tasks_count}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
