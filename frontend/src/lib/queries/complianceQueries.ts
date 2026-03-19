import { useQuery } from "@tanstack/react-query";
import { apiFetch, apiFetchBlob } from "../api";
import type {
  ComplianceControlResourcesResponse,
  ComplianceEvaluation,
  ComplianceFrameworksResponse,
  ComplianceRulesResponse,
} from "../../types/compliance";

export function useFrameworks() {
  return useQuery<ComplianceFrameworksResponse>({
    queryKey: ["compliance", "frameworks"],
    queryFn: () =>
      apiFetch<ComplianceFrameworksResponse>("/compliance/frameworks"),
    staleTime: 300_000,
  });
}

export function useEvaluation(frameworkId: string, enabled: boolean = true) {
  return useQuery<ComplianceEvaluation>({
    queryKey: ["compliance", "evaluate", frameworkId],
    queryFn: () =>
      apiFetch<ComplianceEvaluation>(
        `/compliance/evaluate?framework=${frameworkId}`,
      ),
    enabled: enabled && !!frameworkId,
    staleTime: 300_000,
  });
}

export function useControlResources(
  controlId: string | null,
  frameworkId: string = "cis",
) {
  return useQuery<ComplianceControlResourcesResponse>({
    queryKey: ["compliance", "controls", controlId, "resources", frameworkId],
    queryFn: () =>
      apiFetch<ComplianceControlResourcesResponse>(
        `/compliance/controls/${controlId}/resources?framework=${frameworkId}`,
      ),
    enabled: controlId !== null,
    staleTime: 300_000,
  });
}

export function useRules(frameworkId: string, enabled: boolean = true) {
  return useQuery<ComplianceRulesResponse>({
    queryKey: ["compliance", "rules", frameworkId],
    queryFn: () =>
      apiFetch<ComplianceRulesResponse>(
        `/compliance/rules?framework=${frameworkId}`,
      ),
    enabled: enabled && !!frameworkId,
    staleTime: 300_000,
  });
}

export function useExportReport(frameworkId: string) {
  return useQuery<Blob>({
    queryKey: ["compliance", "report", frameworkId],
    queryFn: () =>
      apiFetchBlob(`/compliance/report?framework=${frameworkId}`),
    enabled: false,
    staleTime: 0,
  });
}
