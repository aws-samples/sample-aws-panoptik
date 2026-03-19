import { cn } from "../../lib/utils";
import type { Recommendation } from "../../types/finops";

interface RecommendationDetailProps {
  recommendation: Recommendation;
  onDismiss: (rec: Recommendation) => void;
  onClose: () => void;
  isDismissing: boolean;
}

const RISK_COLORS: Record<string, string> = {
  low: "text-green-400",
  medium: "text-yellow-400",
  high: "text-red-400",
};

function formatUSD(amount: number): string {
  return `$${amount.toFixed(2)}`;
}

function ConfigCard({
  title,
  config,
}: {
  title: string;
  config: Record<string, unknown>;
}) {
  const entries = Object.entries(config);
  if (entries.length === 0) return null;

  return (
    <div className="rounded-lg border border-border bg-background p-4">
      <p className="mb-2 text-xs font-medium text-muted-foreground">{title}</p>
      {entries.map(([key, value]) => (
        <div key={key} className="flex justify-between gap-2 py-1 text-sm">
          <span className="min-w-0 shrink break-all text-muted-foreground">{key}</span>
          <span className="shrink-0 font-mono text-foreground">{String(value)}</span>
        </div>
      ))}
    </div>
  );
}

export function RecommendationDetail({
  recommendation,
  onDismiss,
  onClose,
  isDismissing,
}: RecommendationDetailProps) {
  const rec = recommendation;

  return (
    <div
      className="flex h-full flex-col border-l border-border bg-card"
      data-testid="recommendation-detail"
    >
      <div className="flex items-center justify-between border-b border-border p-4">
        <h3 className="text-sm font-medium text-foreground">
          Recommendation Detail
        </h3>
        <button
          onClick={onClose}
          className="text-muted-foreground hover:text-foreground"
          aria-label="Close detail panel"
        >
          X
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        <div className="mb-4">
          <p className="text-lg font-medium text-foreground">
            {rec.recommended_action}
          </p>
          <p className="mt-1 text-sm text-muted-foreground">
            {rec.resource_type} - {rec.resource_id}
          </p>
        </div>

        <div className="mb-4 grid grid-cols-2 gap-3">
          <div className="rounded-lg border border-border p-3">
            <p className="text-xs text-muted-foreground">Estimated Savings</p>
            <p className="text-xl font-bold text-green-500">
              {formatUSD(rec.estimated_savings)}
            </p>
          </div>
          <div className="rounded-lg border border-border p-3">
            <p className="text-xs text-muted-foreground">Risk Level</p>
            <p
              className={cn(
                "text-xl font-bold capitalize",
                RISK_COLORS[rec.risk_level] ?? "",
              )}
            >
              {rec.risk_level}
            </p>
          </div>
        </div>

        <div className="mb-4 space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-muted-foreground">Region</span>
            <span className="text-foreground">{rec.region}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Account</span>
            <span className="font-mono text-foreground">{rec.account_id}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Source</span>
            <span className="text-foreground">{rec.source}</span>
          </div>
          {rec.resource_arn && (
            <div>
              <span className="text-muted-foreground">ARN</span>
              <p className="mt-0.5 break-all font-mono text-xs text-foreground">
                {rec.resource_arn}
              </p>
            </div>
          )}
        </div>

        <div className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-2">
          <ConfigCard title="Current Config" config={rec.current_config} />
          <ConfigCard
            title="Recommended Config"
            config={rec.recommended_config}
          />
        </div>
      </div>

      <div className="border-t border-border p-4">
        <button
          onClick={() => onDismiss(rec)}
          disabled={isDismissing}
          className="w-full rounded-md bg-muted px-4 py-2 text-sm font-medium text-foreground transition-colors hover:bg-muted/80 disabled:opacity-50"
        >
          {isDismissing ? "Dismissing..." : "Dismiss Recommendation"}
        </button>
      </div>
    </div>
  );
}
