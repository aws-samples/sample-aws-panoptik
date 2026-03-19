import { useParams, useNavigate } from "react-router-dom";
import { useIncident } from "../lib/queries/incidentQueries";
import { SeverityBadge } from "../components/incidents/SeverityBadge";
import { IncidentStatusControl } from "../components/incidents/IncidentStatusControl";
import { IncidentTimeline } from "../components/incidents/IncidentTimeline";
import { IncidentBlastRadius } from "../components/incidents/IncidentBlastRadius";
import { IncidentMetrics } from "../components/incidents/IncidentMetrics";
import { IncidentLogs } from "../components/incidents/IncidentLogs";
import { IncidentAIPanel } from "../components/incidents/IncidentAIPanel";
import { PanelSkeleton } from "../components/panels/PanelSkeleton";
import { cn } from "../lib/utils";
import { formatDuration } from "../lib/formatDuration";
import type { IncidentStatus } from "../types/incident";

const STATUS_COLORS: Record<IncidentStatus, string> = {
  DETECTED: "bg-red-500/20 text-red-400",
  INVESTIGATING: "bg-orange-500/20 text-orange-400",
  MITIGATED: "bg-yellow-500/20 text-yellow-400",
  RESOLVED: "bg-green-500/20 text-green-400",
};

export function IncidentWarRoomPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { data: incident, isLoading } = useIncident(id);

  if (isLoading) return <PanelSkeleton />;

  if (!incident) {
    return (
      <div className="flex h-full items-center justify-center">
        <p className="text-sm text-muted-foreground">Incident not found.</p>
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col overflow-hidden" data-testid="war-room">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate("/incidents")}
            className="rounded bg-muted px-2 py-1 text-xs text-foreground hover:bg-muted/80"
          >
            Back
          </button>
          <h1 className="max-w-[400px] truncate text-lg font-bold text-foreground">
            {incident.title}
          </h1>
          <SeverityBadge severity={incident.severity} />
          <span
            className={cn(
              "rounded px-2 py-0.5 text-xs font-medium",
              STATUS_COLORS[incident.status] ?? "text-muted-foreground",
            )}
          >
            {incident.status}
          </span>
          <span className="text-xs text-muted-foreground">
            {formatDuration(incident.created_at, incident.resolved_at)}
          </span>
        </div>
        <IncidentStatusControl
          incidentId={incident.id}
          currentStatus={incident.status}
        />
      </div>

      {/* Timeline */}
      <div className="border-b border-border px-4 py-2">
        <IncidentTimeline events={incident.timeline} />
      </div>

      {/* 4-Quadrant Grid */}
      <div className="grid flex-1 grid-cols-1 grid-rows-2 overflow-hidden lg:grid-cols-2">
        {/* Top-left: Blast Radius */}
        <div className="border-b border-r border-border">
          <div className="px-3 py-1.5 text-xs font-medium text-muted-foreground">
            Blast Radius
          </div>
          <div className="h-[calc(100%-28px)]">
            <IncidentBlastRadius incident={incident} />
          </div>
        </div>

        {/* Top-right: Metrics */}
        <div className="border-b border-border">
          <div className="px-3 py-1.5 text-xs font-medium text-muted-foreground">
            Correlated Metrics
          </div>
          <div className="h-[calc(100%-28px)]">
            <IncidentMetrics incident={incident} />
          </div>
        </div>

        {/* Bottom-left: Logs */}
        <div className="border-r border-border">
          <div className="px-3 py-1.5 text-xs font-medium text-muted-foreground">
            Event Log
          </div>
          <div className="h-[calc(100%-28px)]">
            <IncidentLogs incident={incident} />
          </div>
        </div>

        {/* Bottom-right: AI Analysis */}
        <div>
          <div className="px-3 py-1.5 text-xs font-medium text-muted-foreground">
            AI Analysis
          </div>
          <div className="h-[calc(100%-28px)]">
            <IncidentAIPanel incidentId={incident.id} />
          </div>
        </div>
      </div>
    </div>
  );
}
