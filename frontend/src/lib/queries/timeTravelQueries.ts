import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import { useUiStore } from "../../stores/uiStore";

export interface RegionSnapshot {
  region: string;
  resource_count: number;
  alarm_count: number;
  health_status: string;
}

export interface DailySnapshot {
  date: string;
  regions: RegionSnapshot[];
}

interface TimeTravelResponse {
  snapshots: DailySnapshot[];
  start_date: string;
  end_date: string;
}

export function useTimeTravelHistory(enabled: boolean) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<TimeTravelResponse>({
    queryKey: ["time-travel", "history", accountId],
    queryFn: async () => {
      const params = new URLSearchParams({ days: "30" });
      if (accountId) params.set("account_id", accountId);
      return apiFetch<TimeTravelResponse>(`/regions/history?${params.toString()}`);
    },
    enabled,
    staleTime: 5 * 60_000,
    refetchOnWindowFocus: false,
  });
}
