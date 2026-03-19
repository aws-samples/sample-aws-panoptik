import { useState } from "react";
import { HealthBadge } from "./HealthBadge";
import { cn } from "../../../lib/utils";
import type {
  EcsServiceDetail,
  EcsTaskDetail,
  ContainerHierarchy,
} from "../../../types/container";
import { useServiceTasks } from "../../../lib/queries/containerQueries";

type SelectedNode =
  | { type: "service"; arn: string }
  | { type: "task"; arn: string }
  | null;

interface Props {
  hierarchy: ContainerHierarchy;
  selectedNode: SelectedNode;
  onSelectNode: (node: SelectedNode) => void;
}

export function HierarchyTree({ hierarchy, selectedNode, onSelectNode }: Props) {
  const { cluster, services } = hierarchy;

  return (
    <div className="space-y-1 text-sm" data-testid="hierarchy-tree">
      {/* Cluster root */}
      <div className="rounded bg-muted/50 px-3 py-2 font-medium text-foreground">
        <HealthBadge status={cluster.status} />
        <span className="ml-2">{cluster.cluster_name}</span>
        <span className="ml-2 text-xs text-muted-foreground">
          {cluster.active_services_count} services, {cluster.running_tasks_count} tasks
        </span>
      </div>

      {/* Services */}
      <div className="ml-4 space-y-1">
        {services.length === 0 && (
          <p className="py-2 text-muted-foreground">No services</p>
        )}
        {services.map((svc) => (
          <ServiceNode
            key={svc.service_arn}
            service={svc}
            isSelected={
              selectedNode?.type === "service" &&
              selectedNode.arn === svc.service_arn
            }
            selectedNode={selectedNode}
            onSelectNode={onSelectNode}
          />
        ))}
      </div>
    </div>
  );
}

function ServiceNode({
  service,
  isSelected,
  selectedNode,
  onSelectNode,
}: {
  service: EcsServiceDetail;
  isSelected: boolean;
  selectedNode: SelectedNode;
  onSelectNode: (node: SelectedNode) => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const hasMismatch = service.desired_count !== service.running_count;

  return (
    <div>
      <div
        className={cn(
          "flex cursor-pointer items-center gap-2 rounded px-3 py-1.5 hover:bg-muted/50",
          isSelected && "bg-muted"
        )}
        onClick={() => onSelectNode({ type: "service", arn: service.service_arn })}
      >
        <button
          onClick={(e) => {
            e.stopPropagation();
            setExpanded(!expanded);
          }}
          className="w-4 text-muted-foreground"
        >
          {expanded ? "-" : "+"}
        </button>
        <HealthBadge status={service.status} />
        <span className="font-medium text-foreground">{service.service_name}</span>
        <span className="text-xs text-muted-foreground">{service.launch_type}</span>
        <span
          className={cn(
            "text-xs",
            hasMismatch ? "font-bold text-amber-400" : "text-muted-foreground"
          )}
        >
          {service.running_count}/{service.desired_count}
        </span>
      </div>

      {expanded && (
        <TaskList
          serviceArn={service.service_arn}
          selectedNode={selectedNode}
          onSelectNode={onSelectNode}
        />
      )}
    </div>
  );
}

function TaskList({
  serviceArn,
  selectedNode,
  onSelectNode,
}: {
  serviceArn: string;
  selectedNode: SelectedNode;
  onSelectNode: (node: SelectedNode) => void;
}) {
  const { data: tasks, isLoading } = useServiceTasks(serviceArn);

  if (isLoading) {
    return (
      <div className="ml-8 space-y-1 py-1">
        {[1, 2].map((i) => (
          <div key={i} className="h-3 w-32 animate-pulse rounded bg-muted" />
        ))}
      </div>
    );
  }

  if (!tasks?.length) {
    return (
      <div className="ml-8 py-1 text-xs text-muted-foreground">No tasks</div>
    );
  }

  return (
    <div className="ml-8 space-y-0.5">
      {tasks.map((task) => (
        <TaskNode
          key={task.task_arn}
          task={task}
          isSelected={
            selectedNode?.type === "task" && selectedNode.arn === task.task_arn
          }
          onSelect={() => onSelectNode({ type: "task", arn: task.task_arn })}
        />
      ))}
    </div>
  );
}

function TaskNode({
  task,
  isSelected,
  onSelect,
}: {
  task: EcsTaskDetail;
  isSelected: boolean;
  onSelect: () => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const shortId = task.task_arn.split("/").pop() ?? task.task_arn;

  return (
    <div>
      <div
        className={cn(
          "flex cursor-pointer items-center gap-2 rounded px-2 py-1 text-xs hover:bg-muted/50",
          isSelected && "bg-muted"
        )}
        onClick={onSelect}
      >
        <button
          onClick={(e) => {
            e.stopPropagation();
            setExpanded(!expanded);
          }}
          className="w-3 text-muted-foreground"
        >
          {expanded ? "-" : "+"}
        </button>
        <HealthBadge status={task.status} />
        <span className="font-mono text-foreground">{shortId.slice(0, 12)}</span>
        {task.started_at && (
          <span className="text-muted-foreground">
            {new Date(task.started_at).toLocaleTimeString()}
          </span>
        )}
      </div>

      {expanded && task.containers.length > 0 && (
        <div className="ml-6 space-y-0.5 py-0.5">
          {task.containers.map((c) => (
            <div
              key={c.container_arn || c.name}
              className="flex items-center gap-2 px-2 py-0.5 text-xs"
            >
              <HealthBadge status={c.status} />
              <span className="text-foreground">{c.name}</span>
              <span className="text-muted-foreground">
                {c.image.split("/").pop()?.split(":").slice(0, 2).join(":")}
              </span>
              {c.exit_code !== null && c.exit_code !== undefined && (
                <span
                  className={cn(
                    "font-mono",
                    c.exit_code === 0 ? "text-green-400" : "text-red-400"
                  )}
                >
                  exit:{c.exit_code}
                </span>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
