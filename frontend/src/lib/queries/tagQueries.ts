import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type {
  TagComplianceSummary,
  NonCompliantResourcesResponse,
} from "../../types/tags";
import { useUiStore } from "../../stores/uiStore";

export function useTagCompliance() {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<TagComplianceSummary>({
    queryKey: ["tags", "compliance", accountId],
    queryFn: () => {
      const params = accountId ? `?account_id=${accountId}` : "";
      return apiFetch<TagComplianceSummary>(`/tags/compliance${params}`);
    },
    staleTime: 300_000,
  });
}

export function useNonCompliantResources(params?: {
  limit?: number;
  offset?: number;
}) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<NonCompliantResourcesResponse>({
    queryKey: ["tags", "non-compliant", accountId, params],
    queryFn: () => {
      const searchParams = new URLSearchParams();
      if (accountId) searchParams.set("account_id", accountId);
      if (params?.limit) searchParams.set("limit", String(params.limit));
      if (params?.offset)
        searchParams.set("offset", String(params.offset));
      return apiFetch<NonCompliantResourcesResponse>(
        `/tags/non-compliant?${searchParams.toString()}`,
      );
    },
    staleTime: 300_000,
  });
}
