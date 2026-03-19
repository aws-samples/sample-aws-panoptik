/** Health check response from the backend API. */
export interface HealthResponse {
  status: "healthy" | "degraded";
  redis: "connected" | "unavailable";
}

/** View mode for the main dashboard. */
export type ViewMode = "map" | "graph" | "table" | "split";

/** Theme preference. */
export type Theme = "dark" | "light";

/** Detail panel tab. */
export type DetailTab = "metrics" | "logs" | "activity" | "cost" | "security" | "dependencies" | "blast-radius" | "history" | "drift";

export type { HealthStatus, ServiceBreakdown, RegionSummary, RegionResource } from "./region";
export type { MapViewState, RegionMarkerProps, TooltipData } from "./map";
export type { MetricDataPoint, MetricSeries, MetricsResponse, TimeRange } from "./metrics";
export type { CostSummary, CostTrend, CostDataPoint, CostByService, CostByRegion } from "./cost";
export type { DependencyGraph, GraphNode, GraphEdge } from "./graph";
export type { LogEntry, LogsResponse, LogQueryResponse, ActivityEvent, ActivityResponse } from "./logs";
export type { SecurityFinding, SecuritySummary, SecurityFindingsResponse } from "./security";
export type { TagComplianceSummary, NonCompliantResource, NonCompliantResourcesResponse } from "./tags";
export type { SearchResult, StructuredFilter, SearchRequest } from "./search";
export type { Annotation, AnnotationCreate, AnnotationUpdate } from "./annotation";
export type { Bookmark, BookmarkCreate } from "./bookmark";
export type { ResourceSnapshot, ConfigDiff, HistoryResponse, DiffResponse } from "./history";
export type { Recommendation, RecommendationList, FinOpsSummary, SavingsByType, DismissResponse, RecommendationType, RiskLevel, FinOpsFilters } from "./finops";
