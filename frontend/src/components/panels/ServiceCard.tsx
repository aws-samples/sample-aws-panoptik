import type { HealthStatus } from "../../types/region";
import { cn } from "../../lib/utils";

interface ServiceCardProps {
  serviceName: string;
  resourceCount: number;
  healthStatus: HealthStatus;
  dailyCost?: number;
}

const healthColorClass: Record<HealthStatus, string> = {
  healthy: "bg-healthy",
  warning: "bg-warning",
  critical: "bg-critical",
  unknown: "bg-unknown",
};

export function ServiceCard({
  serviceName,
  resourceCount,
  healthStatus,
  dailyCost,
}: ServiceCardProps) {
  return (
    <div className="flex items-center gap-3 rounded-lg border border-border bg-muted/50 p-3">
      <div
        className={cn("h-3 w-3 rounded-full", healthColorClass[healthStatus])}
        aria-label={`Health: ${healthStatus}`}
      />
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium text-foreground">
          {serviceName}
        </p>
        <p className="text-xs text-muted-foreground">
          {resourceCount.toLocaleString()} resources
        </p>
      </div>
      {dailyCost !== undefined && dailyCost > 0 && (
        <span className="shrink-0 text-xs text-muted-foreground">
          ${dailyCost.toFixed(2)}/day
        </span>
      )}
    </div>
  );
}
