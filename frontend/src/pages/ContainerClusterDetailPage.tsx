import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { HierarchyTree } from "../components/panels/containers/HierarchyTree";
import { ServiceDetailPanel } from "../components/panels/containers/ServiceDetailPanel";
import { TaskDetailPanel } from "../components/panels/containers/TaskDetailPanel";
import { ContainerLogViewer } from "../components/panels/containers/ContainerLogViewer";
import { useClusterHierarchy, useServiceTasks } from "../lib/queries/containerQueries";
import { PanelSkeleton } from "../components/panels/PanelSkeleton";

type SelectedNode =
  | { type: "service"; arn: string }
  | { type: "task"; arn: string }
  | null;

export function ContainerClusterDetailPage() {
  const { clusterId } = useParams<{ clusterId: string }>();
  const clusterArn = clusterId ? decodeURIComponent(clusterId) : undefined;
  const { data: hierarchy, isLoading, error } = useClusterHierarchy(clusterArn);
  const [selectedNode, setSelectedNode] = useState<SelectedNode>(null);

  // Get selected service ARN for log viewer
  const selectedServiceArn =
    selectedNode?.type === "service" ? selectedNode.arn : undefined;
  const { data: tasks } = useServiceTasks(selectedServiceArn);
  const allContainers = tasks?.flatMap((t) => t.containers) ?? [];

  if (isLoading) return <PanelSkeleton />;

  if (error || !hierarchy) {
    return (
      <div className="p-6">
        <Link
          to="/containers"
          className="mb-4 inline-block text-sm text-muted-foreground hover:text-foreground"
        >
          &larr; Back to clusters
        </Link>
        <p className="text-lg text-red-400">Cluster not found</p>
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col overflow-hidden" data-testid="cluster-detail-page">
      {/* Header */}
      <div className="border-b border-border px-6 py-3">
        <Link
          to="/containers"
          className="mb-1 inline-block text-xs text-muted-foreground hover:text-foreground"
        >
          &larr; Clusters
        </Link>
        <h1 className="text-xl font-bold text-foreground">
          {hierarchy.cluster.cluster_name}
        </h1>
        <p className="text-xs text-muted-foreground">
          {hierarchy.cluster.region} &middot;{" "}
          {hierarchy.cluster.active_services_count} services &middot;{" "}
          {hierarchy.cluster.running_tasks_count} running tasks
        </p>
      </div>

      {/* Content: tree left, detail right */}
      <div className="flex flex-1 overflow-hidden">
        {/* Tree panel - 40% on desktop, full on mobile */}
        <div className="w-full overflow-auto border-r border-border p-4 md:w-2/5">
          <HierarchyTree
            hierarchy={hierarchy}
            selectedNode={selectedNode}
            onSelectNode={setSelectedNode}
          />
        </div>

        {/* Detail panel - 60% */}
        <div className="hidden w-3/5 overflow-auto md:block">
          {!selectedNode && (
            <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
              Select a service or task from the tree
            </div>
          )}

          {selectedNode?.type === "service" && (
            <div className="space-y-4">
              <ServiceDetailPanel serviceArn={selectedNode.arn} />
              <div className="px-4 pb-4">
                <ContainerLogViewer
                  serviceArn={selectedNode.arn}
                  containers={allContainers}
                />
              </div>
            </div>
          )}

          {selectedNode?.type === "task" && (
            <TaskDetailPanel taskArn={selectedNode.arn} />
          )}
        </div>
      </div>
    </div>
  );
}
