import type { RegionResource } from "../../types/region";

interface AlarmListProps {
  resources: RegionResource[];
}

export function AlarmList({ resources }: AlarmListProps) {
  const alarmed = resources.filter((r) => r.alarmDescription);

  if (alarmed.length === 0) {
    return (
      <p className="py-2 text-sm text-muted-foreground">No active alarms</p>
    );
  }

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-medium text-foreground">
        Active Alarms ({alarmed.length})
      </h4>
      <ul className="space-y-1">
        {alarmed.map((r) => (
          <li
            key={r.resourceId}
            className="flex items-start gap-2 rounded border border-border bg-muted/30 px-3 py-2 text-sm"
          >
            <span
              className={
                r.status === "critical" ? "text-critical" : "text-warning"
              }
              aria-label={r.status}
            >
              {r.status === "critical" ? "!!" : "!"}
            </span>
            <div className="min-w-0 flex-1">
              <p className="font-medium text-foreground">{r.resourceName}</p>
              <p className="text-muted-foreground">{r.alarmDescription}</p>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
