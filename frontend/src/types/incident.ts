export type IncidentSeverity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";

export type IncidentStatus =
  | "DETECTED"
  | "INVESTIGATING"
  | "MITIGATED"
  | "RESOLVED";

export type HypothesisConfidence = "HIGH" | "MEDIUM" | "LOW";

export interface IncidentEvent {
  id: string;
  timestamp: string;
  event_type: string;
  source: string;
  description: string;
  resource_id: string;
  raw_data: Record<string, unknown>;
}

export interface IncidentHypothesis {
  id: string;
  title: string;
  confidence: HypothesisConfidence;
  explanation: string;
  evidence: string[];
  investigation_steps: string[];
}

export interface Incident {
  id: string;
  title: string;
  severity: IncidentSeverity;
  status: IncidentStatus;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  affected_resources: string[];
  timeline: IncidentEvent[];
  hypotheses: IncidentHypothesis[];
  hypotheses_generated_at: string | null;
  account_id: string;
  regions: string[];
  correlated_alarm_arns: string[];
}

export interface IncidentListResponse {
  incidents: Incident[];
  total: number;
}

export const VALID_TRANSITIONS: Record<IncidentStatus, IncidentStatus[]> = {
  DETECTED: ["INVESTIGATING"],
  INVESTIGATING: ["MITIGATED"],
  MITIGATED: ["RESOLVED"],
  RESOLVED: [],
};
