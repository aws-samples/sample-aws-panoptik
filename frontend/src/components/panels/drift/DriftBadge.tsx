import { cn } from "../../../lib/utils";
import type { DriftStatus, ResourceDriftStatus } from "../../../types/drift";

interface DriftBadgeProps {
  status: DriftStatus | ResourceDriftStatus;
}

const statusConfig: Record<
  string,
  { label: string; className: string }
> = {
  IN_SYNC: {
    label: "In Sync",
    className: "bg-green-500/15 text-green-500",
  },
  DRIFTED: {
    label: "Drifted",
    className: "bg-orange-500/15 text-orange-500",
  },
  MODIFIED: {
    label: "Modified",
    className: "bg-orange-500/15 text-orange-500",
  },
  DELETED: {
    label: "Deleted",
    className: "bg-red-500/15 text-red-500",
  },
  NOT_CHECKED: {
    label: "Not Checked",
    className: "bg-gray-500/15 text-gray-400",
  },
};

export function DriftBadge({ status }: DriftBadgeProps) {
  const config = statusConfig[status] ?? statusConfig.NOT_CHECKED;
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium",
        config.className,
      )}
      data-testid="drift-badge"
    >
      {config.label}
    </span>
  );
}
