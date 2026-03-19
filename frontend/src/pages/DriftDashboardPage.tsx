import { useMemo } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { useDriftSummary, useDriftStacks } from "../lib/queries/driftQueries";
import { relativeTime } from "../lib/utils";
import { DriftSummaryCards } from "../components/panels/drift/DriftSummaryCards";
import { StackDriftTable } from "../components/panels/drift/StackDriftTable";

export function DriftDashboardPage() {
  const { data: summary, isLoading: summaryLoading, error: summaryError } = useDriftSummary();
  const { data: stacks, isLoading: stacksLoading } = useDriftStacks();

  const trendData = useMemo(() => {
    if (!summary || !summary.last_scan_time) return [];
    return [
      {
        date: new Date(summary.last_scan_time).toLocaleDateString(),
        percentage: summary.drift_percentage,
      },
    ];
  }, [summary]);

  return (
    <div className="h-full overflow-auto p-6" data-testid="drift-dashboard-page">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-foreground">
          Infrastructure Drift Detector
        </h1>
        {summary?.last_scan_time && (
          <span className="text-xs text-muted-foreground">
            Last scanned: {relativeTime(summary.last_scan_time)}
          </span>
        )}
      </div>

      {/* Loading */}
      {summaryLoading && (
        <div className="space-y-4">
          <div className="grid grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <div
                key={i}
                className="h-20 animate-pulse rounded-lg bg-muted"
              />
            ))}
          </div>
          <div className="h-64 animate-pulse rounded-lg bg-muted" />
        </div>
      )}

      {/* Error */}
      {summaryError && !summaryLoading && (
        <div className="flex flex-col items-center justify-center py-20">
          <p className="text-lg font-medium text-red-500">
            Failed to load drift data
          </p>
          <p className="mt-1 text-sm text-muted-foreground">
            {summaryError instanceof Error
              ? summaryError.message
              : "An unexpected error occurred"}
          </p>
        </div>
      )}

      {/* Empty state */}
      {!summaryLoading && !summaryError && summary && summary.total_stacks === 0 && (
        <div className="flex flex-col items-center justify-center py-20" data-testid="drift-empty">
          <p className="text-lg font-medium text-muted-foreground">
            No scan data available
          </p>
          <p className="mt-1 text-sm text-muted-foreground">
            Drift data will appear after the next scheduled scan.
          </p>
        </div>
      )}

      {/* Dashboard content */}
      {!summaryLoading && summary && summary.total_stacks > 0 && (
        <>
          <DriftSummaryCards summary={summary} />

          {trendData.length > 0 && (
            <div className="mt-6 rounded-lg border border-border bg-card p-4">
              <h3 className="mb-3 text-sm font-medium text-foreground">
                Drift Trend
              </h3>
              <div className="h-48 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                    <XAxis
                      dataKey="date"
                      tick={{ fill: "#9ca3af", fontSize: 11 }}
                    />
                    <YAxis
                      domain={[0, 100]}
                      tick={{ fill: "#9ca3af", fontSize: 11 }}
                      tickFormatter={(v: number) => `${v}%`}
                    />
                    <Tooltip
                      contentStyle={{
                        background: "#1a1a2e",
                        border: "1px solid #374151",
                        borderRadius: 8,
                        fontSize: 12,
                      }}
                      formatter={(value) => [
                        `${Number(value).toFixed(1)}%`,
                        "Drift",
                      ]}
                    />
                    <Line
                      type="monotone"
                      dataKey="percentage"
                      stroke="#f97316"
                      strokeWidth={2}
                      dot={{ r: 4, fill: "#f97316" }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          <div className="mt-6 rounded-lg border border-border bg-card p-4">
            <h3 className="mb-3 text-sm font-medium text-foreground">
              Stacks
            </h3>
            {stacksLoading ? (
              <div className="h-48 animate-pulse rounded bg-muted" />
            ) : (
              <StackDriftTable stacks={stacks ?? []} />
            )}
          </div>
        </>
      )}
    </div>
  );
}
