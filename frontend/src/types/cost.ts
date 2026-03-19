export interface CostDataPoint {
  date: string;
  amount: number;
  currency: string;
}

export interface CostByService {
  service_name: string;
  amount: number;
  currency: string;
}

export interface CostByRegion {
  region: string;
  amount: number;
  currency: string;
}

export interface CostSummary {
  total_daily: number;
  total_monthly: number;
  currency: string;
  by_service: CostByService[];
  by_region: CostByRegion[];
  as_of: string;
}

export interface CostTrend {
  period: string;
  data_points: CostDataPoint[];
  currency: string;
}
