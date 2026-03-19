import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { Skeleton } from "../ui/Skeleton";
import type { FinOpsSummary } from "../../types/finops";

interface SavingsBreakdownChartProps {
  summary: FinOpsSummary | undefined;
  isLoading: boolean;
}

const TYPE_LABELS: Record<string, string> = {
  "right-sizing": "Right-Sizing",
  idle: "Idle Resources",
  "ri-sp": "RI/SP Coverage",
};

const TYPE_COLORS: Record<string, string> = {
  "right-sizing": "#3b82f6",
  idle: "#f59e0b",
  "ri-sp": "#10b981",
};

export function SavingsBreakdownChart({
  summary,
  isLoading,
}: SavingsBreakdownChartProps) {
  if (isLoading) {
    return (
      <div className="rounded-lg border border-border bg-card p-6">
        <Skeleton className="mb-4 h-5 w-48" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  const data = (summary?.by_type ?? []).map((t) => ({
    name: TYPE_LABELS[t.type] ?? t.type,
    savings: t.savings,
    count: t.count,
    type: t.type,
  }));

  if (data.length === 0) {
    return null;
  }

  return (
    <div
      className="rounded-lg border border-border bg-card p-6"
      data-testid="savings-chart"
    >
      <h3 className="mb-4 text-sm font-medium text-foreground">
        Savings by Category
      </h3>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} margin={{ top: 5, right: 20, bottom: 5, left: 20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis
            dataKey="name"
            tick={{ fontSize: 12, fill: "#e5e7eb" }}
          />
          <YAxis
            tickFormatter={(v: number) => `$${v}`}
            tick={{ fontSize: 12, fill: "#9ca3af" }}
          />
          <Tooltip
            formatter={(value) => [
              `$${Number(value).toFixed(2)}`,
              "Savings",
            ]}
            contentStyle={{
              background: "#1a1a2e",
              border: "1px solid #374151",
              borderRadius: "0.5rem",
            }}
          />
          <Bar dataKey="savings" radius={[4, 4, 0, 0]}>
            {data.map((entry) => (
              <Cell
                key={entry.type}
                fill={TYPE_COLORS[entry.type] ?? "#6b7280"}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
