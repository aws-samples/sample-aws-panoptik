export interface SecurityFinding {
  finding_id: string;
  source: "SecurityHub" | "GuardDuty";
  title: string;
  description: string;
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFORMATIONAL";
  status: string;
  resource_arn: string | null;
  resource_type: string | null;
  region: string;
  account_id: string;
  created_at: string;
  updated_at: string;
  compliance_status: string | null;
  recommendation: string | null;
}

export interface SecuritySummary {
  total_findings: number;
  by_severity: Record<string, number>;
  by_region: Record<string, number>;
  compliance_score: number;
  trend: Array<{ date: string; count: number }>;
  security_hub_enabled: boolean;
}

export interface SecurityFindingsResponse {
  findings: SecurityFinding[];
  total: number;
  next_offset: number | null;
}
