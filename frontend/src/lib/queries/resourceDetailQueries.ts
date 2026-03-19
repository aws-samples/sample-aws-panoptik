import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type { MetricsResponse, TimeRange } from "../../types/metrics";
import type { DependencyGraph } from "../../types/graph";

interface AlarmData {
  alarm_name: string;
  alarm_arn: string;
  state: string;
  severity: string;
  resource_id: string;
  region: string;
}

interface SecurityGroupResponse {
  resource_id: string;
  security_groups: {
    group_id: string;
    group_name: string;
    vpc_id: string;
    rules: {
      direction: string;
      protocol: string;
      port_range: string;
      source_dest: string;
      description: string;
    }[];
  }[];
}

export function useResourceMetrics(resourceId: string | null, period: TimeRange = "1h") {
  return useQuery<MetricsResponse>({
    queryKey: ["resources", resourceId, "metrics", period],
    queryFn: () => apiFetch<MetricsResponse>(`/resources/metrics?resource_id=${encodeURIComponent(resourceId!)}&period=${period}`),
    enabled: resourceId !== null,
    staleTime: 60_000,
  });
}

export function useResourceAlarms(resourceId: string | null) {
  return useQuery<AlarmData[]>({
    queryKey: ["resources", resourceId, "alarms"],
    queryFn: () => apiFetch<AlarmData[]>(`/resources/alarms?resource_id=${encodeURIComponent(resourceId!)}`),
    enabled: resourceId !== null,
    staleTime: 30_000,
  });
}

export function useResourceSecurityGroups(resourceId: string | null) {
  return useQuery<SecurityGroupResponse>({
    queryKey: ["resources", resourceId, "security-groups"],
    queryFn: () => apiFetch<SecurityGroupResponse>(`/resources/security-groups?resource_id=${encodeURIComponent(resourceId!)}`),
    enabled: resourceId !== null,
    staleTime: 300_000,
  });
}

interface SecurityContext {
  encrypted_at_rest: boolean | null;
  encrypted_in_transit: boolean | null;
  public_access: boolean | null;
  iam_role: string | null;
}

export function useResourceSecurityContext(resourceId: string | null) {
  return useQuery<SecurityContext>({
    queryKey: ["resources", resourceId, "security-context"],
    queryFn: () => apiFetch<SecurityContext>(`/resources/security-context?resource_id=${encodeURIComponent(resourceId!)}`),
    enabled: resourceId !== null,
    staleTime: 300_000,
  });
}

export function useResourceDependencies(resourceId: string | null) {
  return useQuery<DependencyGraph>({
    queryKey: ["resources", resourceId, "dependencies"],
    queryFn: () => apiFetch<DependencyGraph>(`/resources/dependencies?resource_id=${encodeURIComponent(resourceId!)}`),
    enabled: resourceId !== null,
    staleTime: 120_000,
  });
}
