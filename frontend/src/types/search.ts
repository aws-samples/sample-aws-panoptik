export interface StructuredFilter {
  services: string[];
  regions: string[];
  tags: Record<string, string>;
  health: string[];
  attributes: Record<string, string>;
  cost_threshold: number | null;
  name_pattern: string;
}

export interface SearchRequest {
  query: string;
}

export interface SearchResult {
  resources: Record<string, unknown>[];
  filter_applied: StructuredFilter;
  query: string;
  total: number;
}
