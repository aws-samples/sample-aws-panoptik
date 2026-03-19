import type { Incident } from "../../types/incident";

interface IncidentLogsProps {
  incident: Incident;
}

export function IncidentLogs({ incident }: IncidentLogsProps) {
  // For v1, show timeline events as a log stream (real CloudWatch logs integration in v2)
  const logEntries = [...incident.timeline]
    .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime());

  if (logEntries.length === 0) {
    return (
      <div className="flex h-full items-center justify-center" data-testid="incident-logs-empty">
        <p className="text-sm text-muted-foreground">No log entries available.</p>
      </div>
    );
  }

  return (
    <div className="h-full overflow-auto" data-testid="incident-logs">
      <div className="divide-y divide-border/50">
        {logEntries.map((entry) => {
          const isError =
            entry.event_type === "alarm" || entry.event_type === "security";
          return (
            <div
              key={entry.id}
              className={`px-3 py-1.5 text-xs ${isError ? "bg-red-400/10 text-red-400" : ""}`}
              data-testid="incident-log-entry"
            >
              <span className="mr-2 font-mono text-muted-foreground">
                {new Date(entry.timestamp).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                  second: "2-digit",
                })}
              </span>
              <span className="mr-2 rounded bg-muted px-1 py-0.5 text-[10px] text-muted-foreground">
                {entry.event_type}
              </span>
              <span className="whitespace-pre-wrap break-all">
                {entry.description}
              </span>
              {entry.resource_id && (
                <span className="ml-2 font-mono text-muted-foreground">
                  [{entry.resource_id}]
                </span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
