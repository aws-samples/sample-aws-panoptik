import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type {
  CapacityAlertList,
  CapacitySummary,
  ForecastResponse,
} from "../../types/capacity";
import { useUiStore } from "../../stores/uiStore";

export function useCapacityAlerts(minUrgency?: string) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<CapacityAlertList>({
    queryKey: ["capacity", "alerts", minUrgency, accountId],
    queryFn: () => {
      const params = new URLSearchParams();
      if (minUrgency) params.set("min_urgency", minUrgency);
      if (accountId) params.set("account_id", accountId);
      const qs = params.toString();
      return apiFetch<CapacityAlertList>(
        `/capacity/alerts${qs ? `?${qs}` : ""}`,
      );
    },
    staleTime: 300_000,
  });
}

export function useCapacitySummary() {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<CapacitySummary>({
    queryKey: ["capacity", "summary", accountId],
    queryFn: () => {
      const params = accountId ? `?account_id=${accountId}` : "";
      return apiFetch<CapacitySummary>(`/capacity/summary${params}`);
    },
    staleTime: 300_000,
  });
}

export function useCapacityForecast(
  resourceId: string,
  metric: string = "CPUUtilization",
  horizon: string = "30d",
) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<ForecastResponse>({
    queryKey: ["capacity", "forecast", resourceId, metric, horizon, accountId],
    queryFn: () => {
      const params = new URLSearchParams({ resource_id: resourceId, metric, horizon });
      if (accountId) params.set("account_id", accountId);
      return apiFetch<ForecastResponse>(
        `/capacity/forecast?${params.toString()}`,
      );
    },
    enabled: !!resourceId,
    staleTime: 300_000,
  });
}
