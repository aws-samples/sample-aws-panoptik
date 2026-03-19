import type { CapacityAlert, CapacitySummary } from "../../types/capacity";

interface Props {
  alerts: CapacityAlert[];
  onSelect: (alert: CapacityAlert) => void;
  summary?: CapacitySummary;
}

const urgencyStyles: Record<string, string> = {
  critical: "bg-red-500/20 text-red-400 border-red-500/50",
  warning: "bg-yellow-500/20 text-yellow-400 border-yellow-500/50",
  info: "bg-blue-500/20 text-blue-400 border-blue-500/50",
};

export function CapacityAlertsTable({ alerts, onSelect, summary }: Props) {
  if (alerts.length === 0) {
    const notConfigured = !summary || summary.total_alerts === 0;
    return (
      <div className="rounded-lg border border-border bg-card p-8 text-center">
        <p className="text-sm text-muted-foreground">
          {notConfigured
            ? "Capacity planning not configured. No resources have been assessed."
            : "No capacity alerts. All resources are within safe thresholds."}
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-lg border border-border">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border bg-muted/50">
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Urgency
            </th>
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Resource
            </th>
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Metric
            </th>
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Region
            </th>
            <th className="px-4 py-3 text-right font-medium text-muted-foreground">
              Current
            </th>
            <th className="px-4 py-3 text-right font-medium text-muted-foreground">
              Threshold
            </th>
            <th className="px-4 py-3 text-right font-medium text-muted-foreground">
              Days Until Breach
            </th>
          </tr>
        </thead>
        <tbody>
          {alerts.map((alert, i) => (
            <tr
              key={`${alert.resource_id}-${alert.metric_name}-${i}`}
              className="cursor-pointer border-b border-border hover:bg-muted/30"
              onClick={() => onSelect(alert)}
            >
              <td className="px-4 py-3">
                <span
                  className={`inline-block rounded-full border px-2 py-0.5 text-xs font-medium ${urgencyStyles[alert.urgency] ?? ""}`}
                >
                  {alert.urgency}
                </span>
              </td>
              <td className="px-4 py-3 font-mono text-xs text-foreground">
                {alert.resource_id}
              </td>
              <td className="px-4 py-3 text-muted-foreground">
                {alert.metric_name}
              </td>
              <td className="px-4 py-3 text-muted-foreground">
                {alert.region}
              </td>
              <td className="px-4 py-3 text-right text-foreground">
                {alert.current_value.toFixed(1)}
              </td>
              <td className="px-4 py-3 text-right text-muted-foreground">
                {alert.threshold.toFixed(1)}
              </td>
              <td className="px-4 py-3 text-right font-medium text-foreground">
                {alert.days_until_breach.toFixed(1)}d
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
