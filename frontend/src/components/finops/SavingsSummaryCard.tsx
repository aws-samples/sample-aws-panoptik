import { Skeleton } from "../ui/Skeleton";
import type { FinOpsSummary } from "../../types/finops";

interface SavingsSummaryCardProps {
  summary: FinOpsSummary | undefined;
  isLoading: boolean;
}

function formatCurrency(amount: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

export function SavingsSummaryCard({
  summary,
  isLoading,
}: SavingsSummaryCardProps) {
  if (isLoading) {
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {[1, 2, 3].map((i) => (
          <div key={i} className="rounded-lg border border-border bg-card p-6">
            <Skeleton className="mb-2 h-4 w-32" />
            <Skeleton className="h-9 w-24" />
          </div>
        ))}
      </div>
    );
  }

  return (
    <div
      className="grid grid-cols-1 gap-4 md:grid-cols-3"
      data-testid="savings-summary"
    >
      <div className="rounded-lg border border-border bg-card p-6">
        <p className="text-sm text-muted-foreground">Total Potential Savings</p>
        <p className="text-3xl font-bold text-green-500">
          {formatCurrency(summary?.total_potential_savings ?? 0)}
        </p>
        <p className="mt-1 text-xs text-muted-foreground">per month</p>
      </div>
      <div className="rounded-lg border border-border bg-card p-6">
        <p className="text-sm text-muted-foreground">Realized Savings</p>
        <p className="text-3xl font-bold text-foreground">
          {formatCurrency(summary?.realized_savings ?? 0)}
        </p>
        <p className="mt-1 text-xs text-muted-foreground">from dismissed</p>
      </div>
      <div className="rounded-lg border border-border bg-card p-6">
        <p className="text-sm text-muted-foreground">Recommendations</p>
        <p className="text-3xl font-bold text-foreground">
          {summary?.recommendation_count ?? 0}
        </p>
        <p className="mt-1 text-xs text-muted-foreground">active</p>
      </div>
    </div>
  );
}
