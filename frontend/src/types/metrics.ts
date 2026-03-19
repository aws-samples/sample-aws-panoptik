export type TimeRange = "1h" | "6h" | "1d" | "7d";

export interface MetricDataPoint {
  timestamp: string;
  value: number;
}

export interface MetricSeries {
  metric_name: string;
  namespace: string;
  unit: string;
  data_points: MetricDataPoint[];
}

export interface MetricsResponse {
  resource_id: string;
  resource_type: string;
  period: string;
  series: MetricSeries[];
}
