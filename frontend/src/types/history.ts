export interface ResourceSnapshot {
  timestamp: string;
  configuration: Record<string, unknown>;
  resource_type: string;
  resource_id: string;
}

export interface ConfigDiff {
  field: string;
  before: unknown;
  after: unknown;
}

export interface HistoryResponse {
  snapshots: ResourceSnapshot[];
}

export interface DiffResponse {
  diffs: ConfigDiff[];
  timestamp_a: string;
  timestamp_b: string;
}
