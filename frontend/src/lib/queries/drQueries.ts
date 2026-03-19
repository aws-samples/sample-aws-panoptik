import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type {
  DRGapList,
  DRScorecard,
  ResourceDRStatus,
} from "../../types/dr";
import { useUiStore } from "../../stores/uiStore";

export function useDRScorecard() {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<DRScorecard>({
    queryKey: ["dr", "scorecard", accountId],
    queryFn: () => {
      const params = accountId ? `?account_id=${accountId}` : "";
      return apiFetch<DRScorecard>(`/dr/scorecard${params}`);
    },
    staleTime: 300_000,
  });
}

export function useDRGaps(minGrade?: string) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<DRGapList>({
    queryKey: ["dr", "gaps", minGrade, accountId],
    queryFn: () => {
      const params = new URLSearchParams();
      if (minGrade) params.set("min_grade", minGrade);
      if (accountId) params.set("account_id", accountId);
      const qs = params.toString();
      return apiFetch<DRGapList>(`/dr/gaps${qs ? `?${qs}` : ""}`);
    },
    staleTime: 300_000,
  });
}

export function useDRResourceStatus(resourceId: string) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<ResourceDRStatus>({
    queryKey: ["dr", "resource", resourceId, accountId],
    queryFn: () => {
      const params = new URLSearchParams({ resource_id: resourceId });
      if (accountId) params.set("account_id", accountId);
      return apiFetch<ResourceDRStatus>(
        `/dr/resources/detail?${params.toString()}`,
      );
    },
    enabled: !!resourceId,
    staleTime: 300_000,
  });
}
