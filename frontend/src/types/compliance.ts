export type Grade = "A" | "B" | "C" | "D" | "F";

export interface ComplianceFramework {
  id: string;
  name: string;
  version: string;
  control_count: number;
  is_builtin: boolean;
  coming_soon: boolean;
}

export interface ComplianceFrameworksResponse {
  frameworks: ComplianceFramework[];
}

export interface ComplianceControl {
  control_id: string;
  name: string;
  description: string;
  status: "PASS" | "FAIL";
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  category: string;
  affected_resource_count: number;
  remediation: string;
  iac_snippet: string | null;
  frameworks: string[];
  is_builtin: boolean;
}

export interface ComplianceCategoryScore {
  name: string;
  score: number;
  passing: number;
  failing: number;
}

export interface ComplianceTrendPoint {
  date: string;
  percentage: number;
}

export interface ComplianceEvaluation {
  framework_id: string;
  framework_name: string;
  evaluated_at: string;
  grade: Grade;
  compliance_percentage: number;
  total_controls: number;
  passing: number;
  failing: number;
  categories: ComplianceCategoryScore[];
  controls: ComplianceControl[];
  trend: ComplianceTrendPoint[];
}

export interface ComplianceResource {
  resource_id: string;
  resource_arn: string;
  resource_type: string;
  region: string;
  account_id: string;
  violation: string;
  resource_name: string;
}

export interface ComplianceControlResourcesResponse {
  control_id: string;
  control_name: string;
  resources: ComplianceResource[];
  total: number;
}

export interface ComplianceRulesResponse {
  framework_id: string;
  rules: ComplianceControl[];
  total: number;
}
