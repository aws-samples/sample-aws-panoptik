import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type {
  DriftSummary,
  StackDriftSummary,
  ResourceDrift,
  DriftDiff,
} from "../../types/drift";

export function useDriftSummary() {
  return useQuery<DriftSummary>({
    queryKey: ["drift", "summary"],
    queryFn: () => apiFetch<DriftSummary>("/drift/summary"),
    refetchInterval: 60_000,
  });
}

export function useDriftStacks(filters?: {
  status?: string;
  sort?: string;
  account_id?: string;
}) {
  const params = new URLSearchParams();
  if (filters?.status) params.set("status", filters.status);
  if (filters?.sort) params.set("sort", filters.sort);
  if (filters?.account_id) params.set("account_id", filters.account_id);
  const qs = params.toString();

  return useQuery<StackDriftSummary[]>({
    queryKey: ["drift", "stacks", filters],
    queryFn: () =>
      apiFetch<StackDriftSummary[]>(`/drift/stacks${qs ? `?${qs}` : ""}`),
    staleTime: 60_000,
  });
}

export function useStackResources(stackId: string | null) {
  return useQuery<ResourceDrift[]>({
    queryKey: ["drift", "stacks", stackId, "resources"],
    queryFn: () =>
      apiFetch<ResourceDrift[]>(
        `/drift/stacks/resources?stack_id=${encodeURIComponent(stackId!)}`,
      ),
    enabled: stackId !== null,
    staleTime: 60_000,
  });
}

export function useResourceDiff(resourceId: string | null) {
  return useQuery<DriftDiff>({
    queryKey: ["drift", "resources", resourceId, "diff"],
    queryFn: () =>
      apiFetch<DriftDiff>(
        `/drift/resources/diff?resource_id=${encodeURIComponent(resourceId!)}`,
      ),
    enabled: resourceId !== null,
    staleTime: 60_000,
  });
}

