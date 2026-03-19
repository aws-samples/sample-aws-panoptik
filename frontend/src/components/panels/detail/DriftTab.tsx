import { useNavigate } from "react-router-dom";
import { useQueries } from "@tanstack/react-query";
import { useDriftStacks } from "../../../lib/queries/driftQueries";
import { DriftBadge } from "../drift/DriftBadge";
import { apiFetch } from "../../../lib/api";
import type { StackDriftSummary, ResourceDrift } from "../../../types/drift";

interface DriftTabProps {
  resourceId: string;
}

export function DriftTab({ resourceId }: DriftTabProps) {
  const navigate = useNavigate();
  const { data: stacks, isLoading } = useDriftStacks();

  const driftedStacks =
    stacks?.filter((s: StackDriftSummary) => s.drift_status === "DRIFTED") ??
    [];

  // Fetch resources for each drifted stack to check if THIS resource is drifted
  const resourceQueries = useQueries({
    queries: driftedStacks.map((stack) => ({
      queryKey: ["drift", "stacks", stack.stack_id, "resources"],
      queryFn: () =>
        apiFetch<ResourceDrift[]>(
          `/drift/stacks/resources?stack_id=${encodeURIComponent(stack.stack_id)}`,
        ),
      staleTime: 60_000,
      enabled: driftedStacks.length > 0,
    })),
  });

  const isLoadingResources = resourceQueries.some((q) => q.isLoading);

  if (isLoading || isLoadingResources) {
    return (
      <div className="p-4">
        <div className="h-16 w-full animate-pulse rounded bg-muted" />
      </div>
    );
  }

  // Check if this specific resource appears in any drifted stack's resources
  const matchedResource = resourceQueries
    .flatMap((q) => q.data ?? [])
    .find(
      (r) =>
        (r.physical_id === resourceId || r.resource_id === resourceId) &&
        (r.drift_status === "MODIFIED" || r.drift_status === "DELETED"),
    );

  const isResourceDrifted = matchedResource !== undefined;
  const matchedStack = isResourceDrifted
    ? driftedStacks.find((s) => s.stack_id === matchedResource.stack_id)
    : undefined;

  if (!stacks || stacks.length === 0) {
    return (
      <div className="p-4 text-sm text-muted-foreground" data-testid="drift-tab">
        No drift data available. Run a drift scan to check for configuration drift.
      </div>
    );
  }

  return (
    <div className="p-4" data-testid="drift-tab">
      <div className="mb-3 flex items-center gap-2">
        <span className="text-sm font-medium text-foreground">
          Infrastructure Drift
        </span>
        {isResourceDrifted ? (
          <DriftBadge status="DRIFTED" />
        ) : (
          <DriftBadge status="IN_SYNC" />
        )}
      </div>
      {isResourceDrifted && matchedStack && (
        <div className="space-y-2">
          <p className="text-xs text-muted-foreground">
            This resource has drifted in stack &quot;{matchedStack.stack_name}&quot;
          </p>
          <button
            onClick={() => navigate("/drift")}
            className="text-xs text-primary hover:underline"
          >
            View Drift Dashboard
          </button>
        </div>
      )}
      {!isResourceDrifted && (
        <p className="text-xs text-muted-foreground">
          This resource is in sync with its stack configuration.{" "}
          <button
            onClick={() => navigate("/drift")}
            className="text-primary hover:underline"
          >
            View details
          </button>
        </p>
      )}
    </div>
  );
}
