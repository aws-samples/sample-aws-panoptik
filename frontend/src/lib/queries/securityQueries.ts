import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type {
  SecurityFinding,
  SecurityFindingsResponse,
  SecuritySummary,
} from "../../types/security";
import { useUiStore } from "../../stores/uiStore";

export function useSecurityFindings(params?: {
  severity?: string;
  source?: string;
  region?: string;
  status?: string;
  limit?: number;
  offset?: number;
}) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<SecurityFindingsResponse>({
    queryKey: ["security", "findings", accountId, params],
    queryFn: () => {
      const searchParams = new URLSearchParams();
      if (accountId) searchParams.set("account_id", accountId);
      if (params?.severity) searchParams.set("severity", params.severity);
      if (params?.source) searchParams.set("source", params.source);
      if (params?.region) searchParams.set("region", params.region);
      if (params?.status) searchParams.set("status", params.status);
      if (params?.limit) searchParams.set("limit", String(params.limit));
      if (params?.offset) searchParams.set("offset", String(params.offset));
      return apiFetch<SecurityFindingsResponse>(
        `/security/findings?${searchParams.toString()}`,
      );
    },
    staleTime: 300_000,
  });
}

export function useSecuritySummary() {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<SecuritySummary>({
    queryKey: ["security", "summary", accountId],
    queryFn: () => {
      const params = accountId ? `?account_id=${accountId}` : "";
      return apiFetch<SecuritySummary>(`/security/summary${params}`);
    },
    staleTime: 300_000,
  });
}

export function useResourceFindings(resourceId: string | null) {
  return useQuery<SecurityFinding[]>({
    queryKey: ["resources", resourceId, "findings"],
    queryFn: () => apiFetch<SecurityFinding[]>(`/resources/findings?resource_id=${encodeURIComponent(resourceId!)}`),
    enabled: resourceId !== null,
    staleTime: 300_000,
  });
}
