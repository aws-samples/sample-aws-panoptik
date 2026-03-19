import { useState } from "react";
import { HealthBadge } from "./HealthBadge";
import { cn } from "../../../lib/utils";
import type { DeploymentEvent } from "../../../types/container";

interface Props {
  deployments: DeploymentEvent[];
}

export function DeploymentTimeline({ deployments }: Props) {
  const [activeId, setActiveId] = useState<string | null>(null);

  return (
    <div className="relative" data-testid="deployment-timeline">
      {/* Horizontal line */}
      <div className="absolute left-0 right-0 top-4 h-px bg-border" />

      <div className="flex gap-4 overflow-x-auto pb-2">
        {deployments.map((deployment) => {
          const taskDefRevision =
            deployment.task_definition.split(":").pop() ?? "";
          const isActive = activeId === deployment.id;

          return (
            <div
              key={deployment.id}
              className="relative flex flex-col items-center"
            >
              {/* Node */}
              <button
                onClick={() => setActiveId(isActive ? null : deployment.id)}
                className={cn(
                  "relative z-10 flex h-8 w-8 items-center justify-center rounded-full border-2 text-xs font-bold transition-colors",
                  deployment.status === "PRIMARY"
                    ? "border-green-500 bg-green-500/20 text-green-400"
                    : deployment.status === "ACTIVE"
                      ? "border-blue-500 bg-blue-500/20 text-blue-400"
                      : "border-zinc-500 bg-zinc-500/20 text-zinc-400"
                )}
              >
                {taskDefRevision}
              </button>

              {/* Label */}
              <div className="mt-1 text-center">
                <HealthBadge status={deployment.status} />
                <div className="mt-0.5 text-[10px] text-muted-foreground">
                  {deployment.created_at
                    ? new Date(deployment.created_at).toLocaleDateString()
                    : ""}
                </div>
              </div>

              {/* Popover */}
              {isActive && (
                <div className="absolute top-12 z-20 w-48 rounded border border-border bg-background p-2 text-xs shadow-lg">
                  <div className="space-y-1">
                    <div>
                      <span className="text-muted-foreground">Rollout: </span>
                      <span className="text-foreground">
                        {deployment.rollout_state || "N/A"}
                      </span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Running: </span>
                      <span className="text-foreground">
                        {deployment.running_count}/{deployment.desired_count}
                      </span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Pending: </span>
                      <span className="text-foreground">
                        {deployment.pending_count}
                      </span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Updated: </span>
                      <span className="text-foreground">
                        {deployment.updated_at
                          ? new Date(deployment.updated_at).toLocaleString()
                          : "-"}
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
