import { HealthBadge } from "./HealthBadge";
import { ContainerMetricsPanel } from "./ContainerMetricsPanel";
import { ContainerLogViewer } from "./ContainerLogViewer";
import { useTaskDetail } from "../../../lib/queries/containerQueries";
import { Skeleton } from "../../ui/Skeleton";
import { cn } from "../../../lib/utils";

interface Props {
  taskArn: string;
}

export function TaskDetailPanel({ taskArn }: Props) {
  const { data: task, isLoading } = useTaskDetail(taskArn);

  if (isLoading || !task) {
    return (
      <div className="space-y-3 p-4">
        <Skeleton className="h-5 w-40" />
        <Skeleton className="h-4 w-28" />
        <Skeleton className="h-20 w-full rounded-lg" />
      </div>
    );
  }

  const shortId = task.task_arn.split("/").pop() ?? task.task_arn;

  return (
    <div className="space-y-4 p-4 text-sm" data-testid="task-detail-panel">
      <h3 className="text-lg font-semibold text-foreground">
        Task {shortId.slice(0, 12)}
      </h3>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <span className="text-muted-foreground">Status</span>
          <div className="mt-1">
            <HealthBadge status={task.status} />
          </div>
        </div>
        <div>
          <span className="text-muted-foreground">Launch Type</span>
          <div className="mt-1 text-foreground">{task.launch_type || "-"}</div>
        </div>
        <div>
          <span className="text-muted-foreground">Started</span>
          <div className="mt-1 text-foreground">
            {task.started_at ? new Date(task.started_at).toLocaleString() : "-"}
          </div>
        </div>
        <div>
          <span className="text-muted-foreground">CPU / Memory</span>
          <div className="mt-1 text-foreground">
            {task.cpu || "-"} / {task.memory || "-"}
          </div>
        </div>
      </div>

      {/* Stopped info */}
      {task.status === "STOPPED" && (
        <div className="rounded border border-red-500/30 bg-red-500/10 p-2">
          <div className="text-xs text-red-400">
            {task.stop_code && <span>Stop code: {task.stop_code}</span>}
          </div>
          {task.stopped_reason && (
            <div className="mt-1 text-xs text-red-300">{task.stopped_reason}</div>
          )}
          {task.stopped_at && (
            <div className="mt-1 text-xs text-muted-foreground">
              Stopped: {new Date(task.stopped_at).toLocaleString()}
            </div>
          )}
        </div>
      )}

      {/* Container list */}
      <div>
        <h4 className="mb-2 font-medium text-foreground">
          Containers ({task.containers.length})
        </h4>
        <div className="space-y-2">
          {task.containers.map((c) => (
            <div
              key={c.container_arn || c.name}
              className="rounded border border-border/50 p-2"
            >
              <div className="flex items-center gap-2">
                <HealthBadge status={c.status} />
                <span className="font-medium text-foreground">{c.name}</span>
              </div>
              <div className="mt-1 grid grid-cols-2 gap-1 text-xs">
                <div>
                  <span className="text-muted-foreground">Image: </span>
                  <span className="font-mono text-foreground">{c.image}</span>
                </div>
                <div>
                  <span className="text-muted-foreground">CPU/Mem: </span>
                  <span className="text-foreground">
                    {c.cpu || "-"} / {c.memory || "-"} MB
                  </span>
                </div>
                {c.exit_code !== null && c.exit_code !== undefined && (
                  <div>
                    <span className="text-muted-foreground">Exit: </span>
                    <span
                      className={cn(
                        "font-mono",
                        c.exit_code === 0 ? "text-green-400" : "text-red-400"
                      )}
                    >
                      {c.exit_code}
                    </span>
                  </div>
                )}
                {c.reason && (
                  <div>
                    <span className="text-muted-foreground">Reason: </span>
                    <span className="text-foreground">{c.reason}</span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Metrics - use service ARN from cluster/service context */}
      {task.service_name && task.cluster_arn && (
        <ContainerMetricsPanel
          serviceArn={`${task.cluster_arn.replace(":cluster/", ":service/")}/${task.service_name}`}
        />
      )}

      {/* Container Logs */}
      {task.service_name && task.cluster_arn && task.containers.length > 0 && (
        <ContainerLogViewer
          serviceArn={`${task.cluster_arn.replace(":cluster/", ":service/")}/${task.service_name}`}
          containers={task.containers}
        />
      )}
    </div>
  );
}
