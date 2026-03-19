export type UrgencyLevel = "critical" | "warning" | "info";

export interface ForecastDataPoint {
  timestamp: string;
  value: number;
  is_forecast: boolean;
}

export interface ForecastResponse {
  resource_id: string;
  resource_type: string;
  metric_name: string;
  region: string;
  account_id: string;
  horizon: string;
  data_points: ForecastDataPoint[];
  threshold: number | null;
  days_until_breach: number | null;
  slope: number;
}

export interface CapacityAlert {
  resource_id: string;
  resource_type: string;
  metric_name: string;
  region: string;
  account_id: string;
  current_value: number;
  threshold: number;
  days_until_breach: number;
  urgency: UrgencyLevel;
  recommended_action: string;
  created_at: string;
}

export interface CapacityAlertList {
  alerts: CapacityAlert[];
  total: number;
}

export interface AlertsByUrgency {
  urgency: UrgencyLevel;
  count: number;
}

export interface CapacitySummary {
  total_alerts: number;
  critical_count: number;
  warning_count: number;
  info_count: number;
  by_urgency: AlertsByUrgency[];
  as_of: string;
}
