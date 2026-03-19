import type { CapacitySummary } from "../../types/capacity";

interface Props {
  summary: CapacitySummary | undefined;
  isLoading: boolean;
}

export function CapacitySummaryCard({ summary, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-4 gap-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div
            key={i}
            className="h-24 animate-pulse rounded-lg border border-border bg-muted"
          />
        ))}
      </div>
    );
  }

  const cards = [
    {
      label: "Total Alerts",
      value: summary?.total_alerts ?? 0,
      color: "text-foreground",
    },
    {
      label: "Critical",
      value: summary?.critical_count ?? 0,
      color: "text-red-400",
    },
    {
      label: "Warning",
      value: summary?.warning_count ?? 0,
      color: "text-yellow-400",
    },
    {
      label: "Info",
      value: summary?.info_count ?? 0,
      color: "text-blue-400",
    },
  ];

  return (
    <div className="grid grid-cols-4 gap-4">
      {cards.map((card) => (
        <div
          key={card.label}
          className="rounded-lg border border-border bg-card p-4"
        >
          <p className="text-sm text-muted-foreground">{card.label}</p>
          <p className={`mt-1 text-2xl font-bold ${card.color}`}>
            {card.value}
          </p>
        </div>
      ))}
    </div>
  );
}
