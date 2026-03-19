import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type { CostSummary, CostTrend } from "../../types/cost";
import { useUiStore } from "../../stores/uiStore";

export function useCostSummary() {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<CostSummary>({
    queryKey: ["costs", "summary", accountId],
    queryFn: () => {
      const params = accountId ? `?account_id=${accountId}` : "";
      return apiFetch<CostSummary>(`/costs/summary${params}`);
    },
    staleTime: 300_000,
  });
}

export function useCostTrend(period: string = "30d", service?: string | null) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<CostTrend>({
    queryKey: ["costs", "trend", period, accountId, service ?? null],
    queryFn: () => {
      const params = new URLSearchParams({ period });
      if (accountId) params.set("account_id", accountId);
      if (service) params.set("service", service);
      return apiFetch<CostTrend>(`/costs/trend?${params.toString()}`);
    },
    staleTime: 300_000,
  });
}
