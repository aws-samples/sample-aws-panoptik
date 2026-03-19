import type { DRScorecard } from "../../types/dr";

interface Props {
  scorecard: DRScorecard | undefined;
  isLoading: boolean;
}

const gradeColors: Record<string, string> = {
  A: "text-green-400",
  B: "text-blue-400",
  C: "text-yellow-400",
  D: "text-orange-400",
  F: "text-red-400",
};

export function DRScorecardCard({ scorecard, isLoading }: Props) {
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

  const totalResources = scorecard?.total_resources ?? 0;
  const notConfigured = totalResources === 0;
  const grade = notConfigured ? "--" : (scorecard?.overall_grade ?? "A");

  const cards = [
    {
      label: "Overall Grade",
      value: notConfigured ? "N/A" : grade,
      color: notConfigured ? "text-muted-foreground" : (gradeColors[grade] ?? "text-foreground"),
      large: true,
      subtitle: notConfigured ? "No resources assessed" : undefined,
    },
    {
      label: "Total Resources",
      value: totalResources,
      color: "text-foreground",
    },
    {
      label: "Protected",
      value: scorecard?.protected_count ?? 0,
      color: "text-green-400",
    },
    {
      label: "Gaps Found",
      value: scorecard?.gap_count ?? 0,
      color: scorecard?.gap_count ? "text-red-400" : "text-foreground",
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
          <p
            className={`mt-1 font-bold ${card.color} ${card.large ? "text-4xl" : "text-2xl"}`}
          >
            {card.value}
          </p>
          {"subtitle" in card && card.subtitle && (
            <p className="mt-1 text-xs text-muted-foreground">{card.subtitle}</p>
          )}
        </div>
      ))}
    </div>
  );
}
