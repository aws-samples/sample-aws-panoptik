import { useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { useContainerMetrics } from "../../../lib/queries/containerQueries";
import { cn } from "../../../lib/utils";

const PERIODS = ["1h", "6h", "1d"] as const;

interface Props {
  serviceArn: string;
}

export function ContainerMetricsPanel({ serviceArn }: Props) {
  const [period, setPeriod] = useState<string>("1h");
  const { data: metrics, isLoading } = useContainerMetrics(serviceArn, period);

  if (isLoading) {
    return (
      <div className="space-y-2 py-2">
        <div className="h-4 w-24 animate-pulse rounded bg-muted" />
        <div className="h-32 w-full animate-pulse rounded bg-muted" />
      </div>
    );
  }

  if (!metrics?.length || !metrics[0].timestamps.length) {
    return (
      <div className="rounded border border-border/50 p-3 text-xs text-muted-foreground">
        No Container Insights metrics available. Ensure Container Insights is
        enabled on this cluster.
      </div>
    );
  }

  const m = metrics[0];
  const chartData = m.timestamps.map((ts, i) => ({
    time: new Date(ts).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    }),
    cpu: m.cpu_utilization[i] ?? 0,
    memory: m.memory_utilization[i] ?? 0,
    rx: m.network_rx_bytes[i] ?? 0,
    tx: m.network_tx_bytes[i] ?? 0,
  }));

  return (
    <div data-testid="container-metrics-panel">
      <div className="mb-2 flex items-center justify-between">
        <h4 className="font-medium text-foreground">Container Metrics</h4>
        <div className="flex gap-1">
          {PERIODS.map((p) => (
            <button
              key={p}
              onClick={() => setPeriod(p)}
              className={cn(
                "rounded px-2 py-0.5 text-xs",
                period === p
                  ? "bg-muted text-foreground"
                  : "text-muted-foreground hover:text-foreground"
              )}
            >
              {p}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        <MetricChart title="CPU %" data={chartData} dataKey="cpu" color="#3b82f6" />
        <MetricChart title="Memory (MB)" data={chartData} dataKey="memory" color="#8b5cf6" />
        <MetricChart title="Network RX" data={chartData} dataKey="rx" color="#10b981" />
        <MetricChart title="Network TX" data={chartData} dataKey="tx" color="#f59e0b" />
      </div>
    </div>
  );
}

function MetricChart({
  title,
  data,
  dataKey,
  color,
}: {
  title: string;
  data: Record<string, unknown>[];
  dataKey: string;
  color: string;
}) {
  return (
    <div className="rounded border border-border/50 p-2">
      <div className="mb-1 text-xs text-muted-foreground">{title}</div>
      <ResponsiveContainer width="100%" height={80}>
        <LineChart data={data}>
          <XAxis dataKey="time" hide />
          <YAxis hide />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--background)",
              border: "1px solid var(--border)",
              borderRadius: "4px",
              fontSize: "11px",
            }}
          />
          <Line
            type="monotone"
            dataKey={dataKey}
            stroke={color}
            strokeWidth={1.5}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
