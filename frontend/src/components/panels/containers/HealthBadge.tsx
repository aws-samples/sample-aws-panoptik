import { cn } from "../../../lib/utils";

const STATUS_STYLES: Record<string, string> = {
  ACTIVE: "bg-green-500/20 text-green-400",
  RUNNING: "bg-green-500/20 text-green-400",
  HEALTHY: "bg-green-500/20 text-green-400",
  PRIMARY: "bg-green-500/20 text-green-400",
  COMPLETED: "bg-green-500/20 text-green-400",
  STOPPED: "bg-red-500/20 text-red-400",
  INACTIVE: "bg-zinc-500/20 text-zinc-400",
  UNHEALTHY: "bg-red-500/20 text-red-400",
  FAILED: "bg-red-500/20 text-red-400",
  PENDING: "bg-amber-500/20 text-amber-400",
  IN_PROGRESS: "bg-blue-500/20 text-blue-400",
  DRAINING: "bg-amber-500/20 text-amber-400",
};

export function HealthBadge({ status }: { status: string }) {
  const style = STATUS_STYLES[status] ?? "bg-zinc-500/20 text-zinc-400";
  return (
    <span
      className={cn(
        "inline-block rounded px-2 py-0.5 text-xs font-medium",
        style
      )}
    >
      {status}
    </span>
  );
}
