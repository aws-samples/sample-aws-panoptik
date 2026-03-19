import { HealthBadge } from "./HealthBadge";
import { DeploymentTimeline } from "./DeploymentTimeline";
import { useServiceDetail, useServiceTasks } from "../../../lib/queries/containerQueries";
import { Skeleton } from "../../ui/Skeleton";
import { cn } from "../../../lib/utils";

interface Props {
  serviceArn: string;
}

export function ServiceDetailPanel({ serviceArn }: Props) {
  const { data: service, isLoading } = useServiceDetail(serviceArn);
  const { data: tasks } = useServiceTasks(serviceArn);

  if (isLoading || !service) {
    return (
      <div className="space-y-3 p-4">
        <Skeleton className="h-5 w-48" />
        <Skeleton className="h-4 w-32" />
        <div className="grid grid-cols-3 gap-3">
          {[1, 2, 3].map((i) => <Skeleton key={i} className="h-16 rounded-lg" />)}
        </div>
      </div>
    );
  }

  const hasMismatch = service.desired_count !== service.running_count;

  return (
    <div className="space-y-4 p-4 text-sm" data-testid="service-detail-panel">
      <h3 className="text-lg font-semibold text-foreground">
        {service.service_name}
      </h3>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <span className="text-muted-foreground">Status</span>
          <div className="mt-1">
            <HealthBadge status={service.status} />
          </div>
        </div>
        <div>
          <span className="text-muted-foreground">Launch Type</span>
          <div className="mt-1 text-foreground">{service.launch_type || "-"}</div>
        </div>
        <div>
          <span className="text-muted-foreground">Task Definition</span>
          <div className="mt-1 font-mono text-xs text-foreground">
            {service.task_definition.split("/").pop() ?? service.task_definition}
          </div>
        </div>
        <div>
          <span className="text-muted-foreground">Desired / Running</span>
          <div
            className={cn(
              "mt-1 font-medium",
              hasMismatch ? "text-amber-400" : "text-foreground"
            )}
          >
            {service.running_count} / {service.desired_count}
          </div>
        </div>
      </div>

      {/* Load balancers */}
      {service.load_balancers.length > 0 && (
        <div>
          <h4 className="mb-1 font-medium text-foreground">Load Balancers</h4>
          <div className="space-y-1">
            {service.load_balancers.map((lb, i) => (
              <div
                key={i}
                className="rounded bg-muted/30 px-2 py-1 text-xs text-muted-foreground"
              >
                {String(lb.targetGroupArn ?? lb.containerName ?? JSON.stringify(lb))}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tasks mini-table */}
      {tasks && tasks.length > 0 && (
        <div>
          <h4 className="mb-1 font-medium text-foreground">Tasks ({tasks.length})</h4>
          <div className="max-h-40 overflow-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left text-muted-foreground">
                  <th className="px-2 py-1">Task ID</th>
                  <th className="px-2 py-1">Status</th>
                  <th className="px-2 py-1">Started</th>
                </tr>
              </thead>
              <tbody>
                {tasks.map((task) => {
                  const shortId = task.task_arn.split("/").pop() ?? "";
                  return (
                    <tr
                      key={task.task_arn}
                      className="border-t border-border/30"
                    >
                      <td className="px-2 py-1 font-mono">{shortId.slice(0, 12)}</td>
                      <td className="px-2 py-1">
                        <HealthBadge status={task.status} />
                      </td>
                      <td className="px-2 py-1 text-muted-foreground">
                        {task.started_at
                          ? new Date(task.started_at).toLocaleString()
                          : "-"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Deployment timeline */}
      {service.deployments.length > 0 && (
        <div>
          <h4 className="mb-2 font-medium text-foreground">Deployments</h4>
          <DeploymentTimeline deployments={service.deployments} />
        </div>
      )}
    </div>
  );
}
