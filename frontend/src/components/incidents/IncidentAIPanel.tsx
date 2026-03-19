import { useIncidentHypotheses } from "../../lib/queries/incidentQueries";
import { cn } from "../../lib/utils";
import type { HypothesisConfidence } from "../../types/incident";
import { Skeleton } from "../ui/Skeleton";

interface IncidentAIPanelProps {
  incidentId: string;
}

const CONFIDENCE_COLORS: Record<HypothesisConfidence, string> = {
  HIGH: "bg-green-500/20 text-green-400",
  MEDIUM: "bg-yellow-500/20 text-yellow-400",
  LOW: "bg-gray-500/20 text-gray-400",
};

export function IncidentAIPanel({ incidentId }: IncidentAIPanelProps) {
  const { data: hypotheses, isLoading, error, refetch } = useIncidentHypotheses(incidentId);

  if (isLoading) {
    return (
      <div className="space-y-3 p-3" data-testid="ai-panel-loading">
        <p className="text-sm text-muted-foreground">Analyzing incident...</p>
        <Skeleton className="h-20 w-full" />
        <Skeleton className="h-20 w-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center gap-2 p-6" data-testid="ai-panel-error">
        <p className="text-sm text-muted-foreground">AI analysis temporarily unavailable</p>
        <button
          onClick={() => void refetch()}
          className="rounded bg-muted px-3 py-1 text-xs text-foreground hover:bg-muted/80"
        >
          Retry
        </button>
      </div>
    );
  }

  if (!hypotheses?.length) {
    return (
      <div className="flex h-full items-center justify-center" data-testid="ai-panel-empty">
        <p className="text-sm text-muted-foreground">No hypotheses generated yet.</p>
      </div>
    );
  }

  return (
    <div className="h-full overflow-auto p-3" data-testid="ai-panel">
      <h3 className="mb-3 text-sm font-medium text-foreground">AI Root Cause Analysis</h3>
      <div className="space-y-3">
        {hypotheses.map((hypothesis, idx) => (
          <div key={hypothesis.id} className="rounded border border-border bg-card p-3">
            <div className="flex items-start justify-between gap-2">
              <h4 className="text-sm font-medium text-foreground">
                {idx + 1}. {hypothesis.title}
              </h4>
              <span
                className={cn(
                  "shrink-0 rounded px-2 py-0.5 text-[10px] font-medium",
                  CONFIDENCE_COLORS[hypothesis.confidence],
                )}
              >
                {hypothesis.confidence}
              </span>
            </div>

            <p className="mt-1 text-xs text-muted-foreground">{hypothesis.explanation}</p>

            {hypothesis.evidence.length > 0 && (
              <div className="mt-2">
                <p className="text-[10px] font-medium text-foreground">Evidence:</p>
                <ul className="ml-3 mt-0.5 list-disc text-[10px] text-muted-foreground">
                  {hypothesis.evidence.map((e, i) => (
                    <li key={i}>{e}</li>
                  ))}
                </ul>
              </div>
            )}

            {hypothesis.investigation_steps.length > 0 && (
              <div className="mt-2">
                <p className="text-[10px] font-medium text-foreground">Investigation Steps:</p>
                <ol className="ml-3 mt-0.5 list-decimal text-[10px] text-muted-foreground">
                  {hypothesis.investigation_steps.map((step, i) => (
                    <li key={i}>{step}</li>
                  ))}
                </ol>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
