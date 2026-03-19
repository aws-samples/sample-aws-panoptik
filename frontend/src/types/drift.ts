export type DriftStatus = "IN_SYNC" | "DRIFTED" | "NOT_CHECKED";
export type ResourceDriftStatus = "IN_SYNC" | "MODIFIED" | "DELETED" | "NOT_CHECKED";
export type DriftSeverity = "HIGH" | "MEDIUM" | "LOW";
export type DriftChangeType = "ADD" | "REMOVE" | "NOT_EQUAL";
export interface StackDriftSummary {
  stack_id: string;
  stack_name: string;
  region: string;
  account_id: string;
  total_resources: number;
  drifted_resources: number;
  drift_status: DriftStatus;
  last_scanned: string | null;
}

export interface PropertyDifference {
  path: string;
  expected: string;
  actual: string;
  change_type: DriftChangeType;
}

export interface ResourceDrift {
  resource_id: string;
  logical_id: string;
  physical_id: string;
  resource_type: string;
  stack_id: string;
  stack_name: string;
  drift_status: ResourceDriftStatus;
  expected_properties: Record<string, unknown>;
  actual_properties: Record<string, unknown>;
  property_differences: PropertyDifference[];
  severity: DriftSeverity;
  detected_at: string | null;
}

export interface DriftDiff {
  declared: Record<string, unknown>;
  actual: Record<string, unknown>;
  changes: PropertyDifference[];
}

export interface DriftSummary {
  total_stacks: number;
  stacks_with_drift: number;
  total_drifted_resources: number;
  drift_percentage: number;
  last_scan_time: string | null;
}

