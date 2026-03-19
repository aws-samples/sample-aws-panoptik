import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type { DiffResponse, HistoryResponse } from "../../types/history";

export function useResourceHistory(resourceId: string, start: string, end: string) {
  return useQuery({
    queryKey: ["resource-history", resourceId, start, end],
    queryFn: () =>
      apiFetch<HistoryResponse>(
        `/resources/history?resource_id=${encodeURIComponent(resourceId)}&start=${start}&end=${end}`,
      ),
    enabled: !!resourceId && !!start && !!end,
  });
}

export function useResourceHistoryDiff(
  resourceId: string,
  dateA: string,
  dateB: string,
) {
  return useQuery({
    queryKey: ["resource-history-diff", resourceId, dateA, dateB],
    queryFn: () =>
      apiFetch<DiffResponse>(
        `/resources/history/diff?resource_id=${encodeURIComponent(resourceId)}&date_a=${dateA}&date_b=${dateB}`,
      ),
    enabled: !!resourceId && !!dateA && !!dateB,
  });
}
