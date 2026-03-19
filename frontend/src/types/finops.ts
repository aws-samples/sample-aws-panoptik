export type RecommendationType = "right-sizing" | "idle" | "ri-sp";
export type RiskLevel = "low" | "medium" | "high";

export interface Recommendation {
  id: string;
  type: RecommendationType;
  resource_id: string;
  resource_arn: string;
  resource_type: string;
  region: string;
  current_cost: number;
  estimated_savings: number;
  risk_level: RiskLevel;
  recommended_action: string;
  current_config: Record<string, unknown>;
  recommended_config: Record<string, unknown>;
  source: string;
  account_id: string;
  dismissed: boolean;
  created_at: string;
}

export interface RecommendationList {
  recommendations: Recommendation[];
  total: number;
  filtered_total: number;
}

export interface SavingsByType {
  type: RecommendationType;
  count: number;
  savings: number;
}

export interface FinOpsSummary {
  total_potential_savings: number;
  realized_savings: number;
  recommendation_count: number;
  by_type: SavingsByType[];
  currency: string;
  as_of: string;
}

export interface DismissResponse {
  id: string;
  dismissed: boolean;
}

export interface FinOpsFilters {
  type?: RecommendationType;
  min_savings?: number;
  sort_by?: "savings" | "risk" | "type";
  sort_order?: "asc" | "desc";
}
