import type { DriftSummary } from "../../../types/drift";

interface DriftSummaryCardsProps {
  summary: DriftSummary;
}

export function DriftSummaryCards({ summary }: DriftSummaryCardsProps) {
  const cards = [
    {
      label: "Total Drifted Resources",
      value: summary.total_drifted_resources,
      color: summary.total_drifted_resources > 0 ? "text-orange-500" : "text-foreground",
    },
    {
      label: "Total Stacks",
      value: summary.total_stacks,
      color: "text-foreground",
    },
    {
      label: "Stacks with Drift",
      value: summary.stacks_with_drift,
      color: summary.stacks_with_drift > 0 ? "text-orange-500" : "text-foreground",
    },
    {
      label: "Drift Percentage",
      value: `${summary.drift_percentage}%`,
      color: summary.drift_percentage > 0 ? "text-orange-500" : "text-green-500",
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4" data-testid="drift-summary-cards">
      {cards.map((card) => (
        <div
          key={card.label}
          className="rounded-lg border border-border bg-card p-4"
        >
          <p className="text-xs text-muted-foreground">{card.label}</p>
          <p className={`mt-1 text-2xl font-bold ${card.color}`}>
            {card.value}
          </p>
        </div>
      ))}
    </div>
  );
}
