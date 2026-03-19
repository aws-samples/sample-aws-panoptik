import { Link } from "react-router-dom";
import { useIncidents } from "../../lib/queries/incidentQueries";
import { SeverityBadge } from "./SeverityBadge";
import type { IncidentSeverity } from "../../types/incident";

const SEVERITY_ORDER: Record<IncidentSeverity, number> = {
  CRITICAL: 0,
  HIGH: 1,
  MEDIUM: 2,
  LOW: 3,
};

export function IncidentBanner() {
  const { data } = useIncidents();

  // Filter to active incidents (DETECTED or INVESTIGATING)
  const active = data?.incidents.filter(
    (i) => i.status === "DETECTED" || i.status === "INVESTIGATING",
  );

  if (!active?.length) return null;

  // Show highest severity
  const top = [...active].sort(
    (a, b) =>
      (SEVERITY_ORDER[a.severity as IncidentSeverity] ?? 9) -
      (SEVERITY_ORDER[b.severity as IncidentSeverity] ?? 9),
  )[0];

  return (
    <div
      className="flex items-center gap-3 border-b border-red-500/30 bg-red-500/10 px-4 py-2"
      data-testid="incident-banner"
    >
      <SeverityBadge severity={top.severity as IncidentSeverity} />
      <span className="truncate text-sm text-foreground">{top.title}</span>
      {active.length > 1 && (
        <span className="text-xs text-muted-foreground">
          +{active.length - 1} more
        </span>
      )}
      <Link
        to={`/incidents/${top.id}`}
        className="ml-auto shrink-0 rounded bg-red-600 px-3 py-1 text-xs font-medium text-white hover:bg-red-700"
      >
        Open War Room
      </Link>
    </div>
  );
}
