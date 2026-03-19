import { useState } from "react";
import { useUpdateIncidentStatus } from "../../lib/queries/incidentQueries";
import { cn } from "../../lib/utils";
import type { IncidentStatus } from "../../types/incident";
import { VALID_TRANSITIONS } from "../../types/incident";

interface IncidentStatusControlProps {
  incidentId: string;
  currentStatus: IncidentStatus;
}

const TRANSITION_LABELS: Record<IncidentStatus, string> = {
  DETECTED: "",
  INVESTIGATING: "Start Investigation",
  MITIGATED: "Mark Mitigated",
  RESOLVED: "Resolve Incident",
};

export function IncidentStatusControl({
  incidentId,
  currentStatus,
}: IncidentStatusControlProps) {
  const [confirmResolve, setConfirmResolve] = useState(false);
  const mutation = useUpdateIncidentStatus();
  const nextStatuses = VALID_TRANSITIONS[currentStatus] ?? [];

  if (nextStatuses.length === 0) return null;

  const handleTransition = (status: IncidentStatus) => {
    if (status === "RESOLVED" && !confirmResolve) {
      setConfirmResolve(true);
      return;
    }
    setConfirmResolve(false);
    mutation.mutate({ incidentId, status });
  };

  return (
    <div className="flex items-center gap-2" data-testid="status-control">
      {nextStatuses.map((status) => (
        <div key={status} className="flex items-center gap-1">
          {status === "RESOLVED" && confirmResolve ? (
            <>
              <span className="text-xs text-muted-foreground">Confirm?</span>
              <button
                onClick={() => handleTransition(status)}
                disabled={mutation.isPending}
                className="rounded bg-green-600 px-3 py-1 text-xs font-medium text-white hover:bg-green-700 disabled:opacity-50"
              >
                Yes, Resolve
              </button>
              <button
                onClick={() => setConfirmResolve(false)}
                className="rounded bg-muted px-3 py-1 text-xs font-medium text-foreground hover:bg-muted/80"
              >
                Cancel
              </button>
            </>
          ) : (
            <button
              onClick={() => handleTransition(status)}
              disabled={mutation.isPending}
              className={cn(
                "rounded px-3 py-1 text-xs font-medium text-white disabled:opacity-50",
                status === "RESOLVED"
                  ? "bg-green-600 hover:bg-green-700"
                  : "bg-blue-600 hover:bg-blue-700",
              )}
            >
              {mutation.isPending ? "Updating..." : TRANSITION_LABELS[status]}
            </button>
          )}
        </div>
      ))}
    </div>
  );
}
