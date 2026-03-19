import {
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ForecastResponse } from "../../types/capacity";

interface Props {
  forecast: ForecastResponse | undefined;
  isLoading: boolean;
}

export function ForecastChart({ forecast, isLoading }: Props) {
  if (isLoading) {
    return (
      <div className="h-64 animate-pulse rounded-lg border border-border bg-muted" />
    );
  }

  if (!forecast || forecast.data_points.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-lg border border-border bg-card">
        <p className="text-sm text-muted-foreground">
          No forecast data available
        </p>
      </div>
    );
  }

  const chartData = forecast.data_points.map((dp) => ({
    timestamp: new Date(dp.timestamp).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
    }),
    value: dp.is_forecast ? undefined : dp.value,
    forecast: dp.is_forecast ? dp.value : undefined,
  }));

  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-medium text-foreground">
          {forecast.metric_name} - {forecast.resource_id}
        </h3>
        {forecast.days_until_breach != null && (
          <span className="rounded-full bg-red-500/20 px-2 py-0.5 text-xs font-medium text-red-400">
            Breach in {forecast.days_until_breach}d
          </span>
        )}
      </div>
      <ResponsiveContainer width="100%" height={240}>
        <ComposedChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
          <XAxis
            dataKey="timestamp"
            tick={{ fontSize: 11, fill: "#9ca3af" }}
            interval="preserveStartEnd"
          />
          <YAxis
            tick={{ fontSize: 11, fill: "#9ca3af" }}
          />
          <Tooltip
            contentStyle={{
              background: "#1a1a2e",
              border: "1px solid #374151",
              borderRadius: "6px",
              fontSize: "12px",
            }}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke="#3b82f6"
            strokeWidth={2}
            dot={false}
            name="Actual"
          />
          <Line
            type="monotone"
            dataKey="forecast"
            stroke="#3b82f6"
            strokeWidth={2}
            strokeDasharray="5 5"
            dot={false}
            name="Forecast"
          />
          {forecast.threshold != null && (
            <ReferenceLine
              y={forecast.threshold}
              stroke="#ef4444"
              strokeDasharray="3 3"
              label={{
                value: `Threshold: ${forecast.threshold}`,
                position: "right",
                fontSize: 11,
                fill: "#ef4444",
              }}
            />
          )}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
