import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type {
  ContainerHierarchy,
  ContainerMetrics,
  EcsClusterSummary,
  EcsServiceDetail,
  EcsTaskDetail,
  LogAnalysis,
} from "../../types/container";
import type { LogsResponse } from "../../types/logs";

export function useEcsClusters(filters?: {
  account_id?: string;
  region?: string;
}) {
  return useQuery<EcsClusterSummary[]>({
    queryKey: ["ecs-clusters", filters],
    queryFn: () => {
      const params = new URLSearchParams();
      if (filters?.account_id) params.set("account_id", filters.account_id);
      if (filters?.region) params.set("region", filters.region);
      const qs = params.toString();
      return apiFetch<EcsClusterSummary[]>(
        `/containers/clusters${qs ? `?${qs}` : ""}`
      );
    },
    refetchInterval: 30_000,
  });
}

export function useClusterHierarchy(clusterArn: string | undefined) {
  return useQuery<ContainerHierarchy>({
    queryKey: ["ecs-cluster-hierarchy", clusterArn],
    queryFn: () =>
      apiFetch<ContainerHierarchy>(
        `/containers/clusters/${encodeURIComponent(clusterArn!)}/hierarchy`
      ),
    enabled: !!clusterArn,
    refetchInterval: 30_000,
  });
}

export function useServiceDetail(serviceArn: string | undefined) {
  return useQuery<EcsServiceDetail>({
    queryKey: ["ecs-service", serviceArn],
    queryFn: () =>
      apiFetch<EcsServiceDetail>(
        `/containers/services/${encodeURIComponent(serviceArn!)}/detail`
      ),
    enabled: !!serviceArn,
  });
}

export function useServiceTasks(serviceArn: string | undefined) {
  return useQuery<EcsTaskDetail[]>({
    queryKey: ["ecs-service-tasks", serviceArn],
    queryFn: () =>
      apiFetch<EcsTaskDetail[]>(
        `/containers/services/${encodeURIComponent(serviceArn!)}/tasks`
      ),
    enabled: !!serviceArn,
    refetchInterval: 30_000,
  });
}

export function useTaskDetail(taskArn: string | undefined) {
  return useQuery<EcsTaskDetail>({
    queryKey: ["ecs-task", taskArn],
    queryFn: () =>
      apiFetch<EcsTaskDetail>(
        `/containers/tasks/${encodeURIComponent(taskArn!)}`
      ),
    enabled: !!taskArn,
  });
}

export function useContainerMetrics(
  serviceArn: string | undefined,
  period: string = "1h"
) {
  return useQuery<ContainerMetrics[]>({
    queryKey: ["ecs-metrics", serviceArn, period],
    queryFn: () =>
      apiFetch<ContainerMetrics[]>(
        `/containers/services/${encodeURIComponent(serviceArn!)}/metrics?period=${period}`
      ),
    enabled: !!serviceArn,
    staleTime: 60_000,
  });
}

export function useContainerLogs(
  serviceArn: string | undefined,
  container: string = "",
  limit: number = 100,
  hours: number = 1
) {
  return useQuery<LogsResponse>({
    queryKey: ["ecs-logs", serviceArn, container, limit, hours],
    queryFn: () => {
      const params = new URLSearchParams();
      if (container) params.set("container", container);
      params.set("limit", String(limit));
      params.set("hours", String(hours));
      return apiFetch<LogsResponse>(
        `/containers/services/${encodeURIComponent(serviceArn!)}/logs?${params.toString()}`
      );
    },
    enabled: !!serviceArn,
  });
}

export function useLogAnalysis(
  serviceArn: string | undefined,
  container: string = "",
  enabled: boolean = false
) {
  return useQuery<LogAnalysis>({
    queryKey: ["ecs-log-analysis", serviceArn, container],
    queryFn: () => {
      const params = new URLSearchParams();
      if (container) params.set("container", container);
      return apiFetch<LogAnalysis>(
        `/containers/services/${encodeURIComponent(serviceArn!)}/logs/analyze?${params.toString()}`
      );
    },
    enabled: !!serviceArn && enabled,
    staleTime: 5 * 60_000,
  });
}
