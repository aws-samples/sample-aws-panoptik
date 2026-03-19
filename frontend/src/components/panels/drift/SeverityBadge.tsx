import { cn } from "../../../lib/utils";
import type { DriftSeverity } from "../../../types/drift";

interface SeverityBadgeProps {
  severity: DriftSeverity;
}

const severityConfig: Record<DriftSeverity, { label: string; className: string }> = {
  HIGH: {
    label: "High",
    className: "bg-red-500/15 text-red-500",
  },
  MEDIUM: {
    label: "Medium",
    className: "bg-orange-500/15 text-orange-500",
  },
  LOW: {
    label: "Low",
    className: "bg-gray-500/15 text-gray-400",
  },
};

export function SeverityBadge({ severity }: SeverityBadgeProps) {
  const config = severityConfig[severity];
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium",
        config.className,
      )}
      data-testid="severity-badge"
    >
      {config.label}
    </span>
  );
}
