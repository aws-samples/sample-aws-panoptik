export interface TagComplianceSummary {
  total_resources: number;
  compliant_resources: number;
  compliance_percentage: number;
  missing_tags: Record<string, number>;
}

export interface NonCompliantResource {
  resource_arn: string;
  resource_type: string;
  region: string;
  existing_tags: Record<string, string>;
  missing_tags: string[];
}

export interface NonCompliantResourcesResponse {
  resources: NonCompliantResource[];
  total: number;
  next_offset: number | null;
}
