import { cn } from "../../lib/utils";
import type { IncidentSeverity } from "../../types/incident";

const SEVERITY_COLORS: Record<IncidentSeverity, string> = {
  CRITICAL: "bg-red-500",
  HIGH: "bg-orange-500",
  MEDIUM: "bg-yellow-500",
  LOW: "bg-blue-500",
};

interface SeverityBadgeProps {
  severity: IncidentSeverity;
  className?: string;
}

export function SeverityBadge({ severity, className }: SeverityBadgeProps) {
  return (
    <span
      className={cn(
        "inline-block rounded px-2 py-0.5 text-xs font-medium text-white",
        SEVERITY_COLORS[severity] ?? "bg-gray-500",
        className,
      )}
      data-testid="severity-badge"
    >
      {severity}
    </span>
  );
}
