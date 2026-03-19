import type { Incident } from "../../types/incident";

interface IncidentMetricsProps {
  incident: Incident;
}

export function IncidentMetrics({ incident }: IncidentMetricsProps) {
  // Extract metric-related events from timeline
  const alarmEvents = incident.timeline.filter(
    (e) => e.event_type === "alarm" || e.event_type === "metric",
  );

  if (alarmEvents.length === 0) {
    return (
      <div className="flex h-full items-center justify-center" data-testid="incident-metrics-empty">
        <p className="text-sm text-muted-foreground">No correlated metrics available.</p>
      </div>
    );
  }

  return (
    <div className="h-full overflow-auto p-3" data-testid="incident-metrics">
      <h3 className="mb-2 text-sm font-medium text-foreground">Correlated Alarms</h3>
      <div className="space-y-2">
        {alarmEvents.map((event) => {
          const namespace = String(event.raw_data?.namespace ?? event.source ?? "");
          const metricName = String(event.raw_data?.metric_name ?? "");
          const threshold = event.raw_data?.threshold;

          return (
            <div
              key={event.id}
              className="rounded border border-border bg-card p-2"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-foreground">
                  {event.description}
                </span>
                <span className="text-[10px] text-muted-foreground">
                  {new Date(event.timestamp).toLocaleTimeString()}
                </span>
              </div>
              <div className="mt-1 flex gap-3 text-[10px] text-muted-foreground">
                {namespace && <span>Namespace: {namespace}</span>}
                {metricName && <span>Metric: {metricName}</span>}
                {threshold != null && <span>Threshold: {String(threshold)}</span>}
              </div>
              {event.resource_id && (
                <p className="mt-1 truncate font-mono text-[10px] text-muted-foreground">
                  {event.resource_id}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
