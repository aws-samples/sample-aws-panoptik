import { useState } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { useResourceMetrics, useResourceAlarms } from "../../../lib/queries/resourceDetailQueries";
import type { TimeRange } from "../../../types/metrics";
import { TimeRangeSelector } from "./TimeRangeSelector";
import { Skeleton } from "../../ui/Skeleton";

interface MetricsTabProps {
  resourceId: string;
}

const CHART_COLORS = ["#3b82f6", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899"];

/** Fallback unit map for older API responses that don't include series.unit */
const METRIC_UNITS: Record<string, string> = {
  CPUUtilization: "Percent",
  MemoryUtilization: "Percent",
  NetworkIn: "Bytes",
  NetworkOut: "Bytes",
  DiskReadOps: "Count",
  DiskWriteOps: "Count",
  StatusCheckFailed: "Count",
  DatabaseConnections: "Count",
  ReadLatency: "Milliseconds",
  WriteLatency: "Milliseconds",
  Invocations: "Count",
  Duration: "Milliseconds",
  Errors: "Count",
  Throttles: "Count",
  ConcurrentExecutions: "Count",
  RequestCount: "Count",
  TargetResponseTime: "Milliseconds",
  HTTPCode_Target_5XX_Count: "Count",
  ConsumedReadCapacityUnits: "Count",
  ConsumedWriteCapacityUnits: "Count",
  ThrottledRequests: "Count",
  RunningTaskCount: "Count",
  BucketSizeBytes: "Bytes",
  NumberOfObjects: "Count",
};

function formatYAxisTick(value: number, unit: string): string {
  if (unit === "Megabytes") {
    if (value >= 1_024) return `${(value / 1_024).toFixed(1)}GB`;
    return `${value.toFixed(0)}MB`;
  }
  if (unit === "Bytes" || unit === "bytes") {
    if (value >= 1_073_741_824) return `${(value / 1_073_741_824).toFixed(1)}GB`;
    if (value >= 1_048_576) return `${(value / 1_048_576).toFixed(1)}MB`;
    if (value >= 1_024) return `${(value / 1_024).toFixed(1)}KB`;
    return `${value}B`;
  }
  if (unit === "Percent" || unit === "%") {
    return `${value.toFixed(1)}%`;
  }
  if (unit === "Milliseconds" || unit === "ms") {
    if (value >= 1000) return `${(value / 1000).toFixed(1)}s`;
    return `${value.toFixed(0)}ms`;
  }
  if (unit === "Seconds") {
    if (value >= 60) return `${(value / 60).toFixed(1)}m`;
    return `${value.toFixed(2)}s`;
  }
  if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `${(value / 1_000).toFixed(1)}K`;
  return String(Math.round(value * 100) / 100);
}

export function MetricsTab({ resourceId }: MetricsTabProps) {
  const [timeRange, setTimeRange] = useState<TimeRange>("1h");
  const { data: metrics, isLoading: metricsLoading } = useResourceMetrics(
    resourceId,
    timeRange,
  );
  const { data: alarms } = useResourceAlarms(resourceId);

  const activeAlarms = alarms?.filter((a) => a.state === "ALARM") ?? [];

  if (metricsLoading) {
    return (
      <div className="space-y-4 p-4">
        <Skeleton className="h-6 w-32" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-4 p-4" data-testid="metrics-tab">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <h3 className="text-sm font-medium text-foreground">Metrics</h3>
          {activeAlarms.length > 0 && (
            <span className="rounded-full bg-critical/20 px-2 py-0.5 text-xs font-medium text-critical">
              {activeAlarms.length} active alarm{activeAlarms.length > 1 ? "s" : ""}
            </span>
          )}
        </div>
        <TimeRangeSelector value={timeRange} onChange={setTimeRange} />
      </div>

      {metrics?.series.length === 0 && (
        <p className="py-8 text-center text-sm text-muted-foreground">
          No metrics available for this resource type.
        </p>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {metrics?.series.map((series, idx) => {
          const unit = series.unit || METRIC_UNITS[series.metric_name] || "";
          const unitLabel =
            unit === "Megabytes" ? "MB" :
            unit === "Bytes" ? "bytes" :
            unit === "Percent" ? "%" :
            unit === "Milliseconds" ? "ms" :
            unit === "Seconds" ? "s" :
            unit === "Count" ? "count" :
            unit;
          const chartData = series.data_points.map((dp) => ({
            time: new Date(dp.timestamp).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
            }),
            value: dp.value,
          }));

          return (
            <div key={series.metric_name} className="rounded-lg border border-border p-3">
              <p className="mb-2 text-xs font-medium text-muted-foreground">
                {series.metric_name}
                {unitLabel && <span className="ml-1 text-muted-foreground/60">({unitLabel})</span>}
              </p>
              <ResponsiveContainer width="100%" height={150}>
                <AreaChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                  <XAxis
                    dataKey="time"
                    tick={{ fontSize: 10, fill: "#9ca3af" }}
                    interval="preserveStartEnd"
                  />
                  <YAxis
                    tick={{ fontSize: 10, fill: "#9ca3af" }}
                    width={55}
                    tickFormatter={(v: number) => formatYAxisTick(v, unit)}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "#1a1a2e",
                      border: "1px solid #374151",
                      borderRadius: 8,
                      fontSize: 12,
                    }}
                    formatter={(value) => [
                      formatYAxisTick(Number(value), unit),
                      series.metric_name,
                    ]}
                  />
                  <Area
                    type="monotone"
                    dataKey="value"
                    stroke={CHART_COLORS[idx % CHART_COLORS.length]}
                    fill={CHART_COLORS[idx % CHART_COLORS.length]}
                    fillOpacity={0.15}
                    strokeWidth={2}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          );
        })}
      </div>
    </div>
  );
}
