import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { SeverityBadge } from "../components/incidents/SeverityBadge";
import { useIncidents } from "../lib/queries/incidentQueries";
import { cn } from "../lib/utils";
import { formatDuration } from "../lib/formatDuration";
import type { IncidentSeverity, IncidentStatus } from "../types/incident";
import { PanelSkeleton } from "../components/panels/PanelSkeleton";

const STATUS_COLORS: Record<IncidentStatus, string> = {
  DETECTED: "bg-red-500/20 text-red-400",
  INVESTIGATING: "bg-orange-500/20 text-orange-400",
  MITIGATED: "bg-yellow-500/20 text-yellow-400",
  RESOLVED: "bg-green-500/20 text-green-400",
};

export function IncidentsPage() {
  const navigate = useNavigate();
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [severityFilter, setSeverityFilter] = useState<string>("");

  const { data, isLoading } = useIncidents({
    status: statusFilter || undefined,
    severity: severityFilter || undefined,
  });

  if (isLoading) return <PanelSkeleton />;

  return (
    <div className="h-full overflow-auto p-6" data-testid="incidents-page">
      <h1 className="mb-6 text-2xl font-bold text-foreground">Incidents</h1>

      {/* Filters */}
      <div className="mb-4 flex gap-3">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded border border-border bg-background px-3 py-1.5 text-sm text-foreground"
          aria-label="Filter by status"
        >
          <option value="">All Statuses</option>
          <option value="DETECTED">Detected</option>
          <option value="INVESTIGATING">Investigating</option>
          <option value="MITIGATED">Mitigated</option>
          <option value="RESOLVED">Resolved</option>
        </select>
        <select
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
          className="rounded border border-border bg-background px-3 py-1.5 text-sm text-foreground"
          aria-label="Filter by severity"
        >
          <option value="">All Severities</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>
      </div>

      {/* Table */}
      {!data?.incidents.length ? (
        <div className="flex flex-col items-center justify-center py-16">
          <p className="text-lg text-muted-foreground">No incidents detected</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Incidents are automatically created when correlated alarms are detected.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left text-muted-foreground">
                <th className="px-3 py-2">Severity</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2">Title</th>
                <th className="px-3 py-2">Duration</th>
                <th className="px-3 py-2">Affected</th>
                <th className="px-3 py-2">Created</th>
              </tr>
            </thead>
            <tbody>
              {data.incidents.map((incident) => (
                <tr
                  key={incident.id}
                  onClick={() => navigate(`/incidents/${incident.id}`)}
                  className="cursor-pointer border-b border-border/50 hover:bg-muted/50"
                  data-testid="incident-row"
                >
                  <td className="px-3 py-2">
                    <SeverityBadge severity={incident.severity as IncidentSeverity} />
                  </td>
                  <td className="px-3 py-2">
                    <span
                      className={cn(
                        "inline-block rounded px-2 py-0.5 text-xs font-medium",
                        STATUS_COLORS[incident.status as IncidentStatus] ?? "text-muted-foreground",
                      )}
                    >
                      {incident.status}
                    </span>
                  </td>
                  <td className="max-w-[300px] truncate px-3 py-2 text-foreground">
                    {incident.title}
                  </td>
                  <td className="px-3 py-2 text-muted-foreground">
                    {formatDuration(incident.created_at, incident.resolved_at)}
                  </td>
                  <td className="px-3 py-2 text-muted-foreground">
                    {incident.affected_resources.length}
                  </td>
                  <td className="px-3 py-2 text-muted-foreground">
                    {new Date(incident.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-2 text-xs text-muted-foreground">
            Showing {data.incidents.length} of {data.total} incidents
          </p>
        </div>
      )}
    </div>
  );
}
