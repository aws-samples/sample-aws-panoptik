import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type {
  DismissResponse,
  FinOpsFilters,
  FinOpsSummary,
  RecommendationList,
} from "../../types/finops";
import { useUiStore } from "../../stores/uiStore";

export function useFinOpsRecommendations(filters: FinOpsFilters = {}) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<RecommendationList>({
    queryKey: ["finops", "recommendations", filters, accountId],
    queryFn: () => {
      const params = new URLSearchParams();
      if (filters.type) params.set("type", filters.type);
      if (filters.min_savings !== undefined)
        params.set("min_savings", String(filters.min_savings));
      if (filters.sort_by) params.set("sort_by", filters.sort_by);
      if (filters.sort_order) params.set("sort_order", filters.sort_order);
      if (accountId) params.set("account_id", accountId);
      const qs = params.toString();
      return apiFetch<RecommendationList>(
        `/finops/recommendations${qs ? `?${qs}` : ""}`,
      );
    },
    staleTime: 300_000,
  });
}

export function useFinOpsSummary() {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<FinOpsSummary>({
    queryKey: ["finops", "summary", accountId],
    queryFn: () => {
      const params = accountId ? `?account_id=${accountId}` : "";
      return apiFetch<FinOpsSummary>(`/finops/summary${params}`);
    },
    staleTime: 300_000,
  });
}

export function useDismissRecommendation() {
  const queryClient = useQueryClient();

  return useMutation<
    DismissResponse,
    Error,
    { recommendationId: string; accountId: string }
  >({
    mutationFn: ({ recommendationId, accountId }) =>
      apiFetch<DismissResponse>(
        `/finops/recommendations/${recommendationId}/dismiss?account_id=${encodeURIComponent(accountId)}`,
        { method: "POST" },
      ),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["finops"] });
    },
  });
}
