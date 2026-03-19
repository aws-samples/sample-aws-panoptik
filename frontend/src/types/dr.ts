export type DRGrade = "A" | "B" | "C" | "D" | "F";

export interface ResourceDRStatus {
  resource_id: string;
  resource_type: string;
  region: string;
  account_id: string;
  backup_enabled: boolean;
  replication_enabled: boolean;
  multi_az: boolean;
  additional_checks: Record<string, boolean>;
  score: number;
  grade: DRGrade;
  gaps: string[];
}

export interface ServiceDRScore {
  service_name: string;
  resource_count: number;
  protected_count: number;
  unprotected_count: number;
  average_score: number;
  grade: DRGrade;
}

export interface DRScorecard {
  overall_grade: DRGrade;
  overall_score: number;
  total_resources: number;
  protected_count: number;
  unprotected_count: number;
  gap_count: number;
  services: ServiceDRScore[];
  as_of: string;
}

export interface DRGap {
  resource_id: string;
  resource_type: string;
  region: string;
  account_id: string;
  gap_type: string;
  recommendation: string;
  grade: DRGrade;
}

export interface DRGapList {
  gaps: DRGap[];
  total: number;
}
