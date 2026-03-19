import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type { LogsResponse, ActivityResponse } from "../../types/logs";

export function useResourceLogs(
  resourceId: string | null,
  options?: { enabled?: boolean; filter?: string },
) {
  const isActive = options?.enabled ?? true;
  const filter = options?.filter ?? "";

  return useQuery<LogsResponse>({
    queryKey: ["resources", resourceId, "logs", filter],
    queryFn: () => {
      const params = new URLSearchParams({ limit: "200" });
      if (filter) params.set("filter", filter);
      return apiFetch<LogsResponse>(
        `/resources/logs?resource_id=${encodeURIComponent(resourceId!)}&${params.toString()}`,
      );
    },
    enabled: resourceId !== null && isActive,
    staleTime: 5_000,
    refetchInterval: isActive ? 5_000 : false,
  });
}

export function useResourceActivity(
  resourceId: string | null,
  days: number = 7,
) {
  return useQuery<ActivityResponse>({
    queryKey: ["resources", resourceId, "activity", days],
    queryFn: () =>
      apiFetch<ActivityResponse>(
        `/resources/activity?resource_id=${encodeURIComponent(resourceId!)}&days=${days}`,
      ),
    enabled: resourceId !== null,
    staleTime: 60_000,
  });
}
