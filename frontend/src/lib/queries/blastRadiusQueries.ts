import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";

export interface BlastRadiusResult {
  root_id: string;
  affected_resources: {
    id: string;
    resource_type: string;
    name: string;
    region: string;
    health_status: string;
    service: string;
  }[];
  edges: { source: string; target: string; relationship_type: string }[];
  impact_summary: {
    total_affected: number;
    services_affected: string[];
    severity_score: string;
  };
}

export function useBlastRadius(resourceId: string, enabled: boolean = false) {
  return useQuery({
    queryKey: ["blast-radius", resourceId],
    queryFn: () =>
      apiFetch<BlastRadiusResult>(
        `/resources/blast-radius?resource_id=${encodeURIComponent(resourceId)}`,
      ),
    enabled: !!resourceId && enabled,
  });
}

export function useBlastRadiusExport(resourceId: string) {
  return useQuery({
    queryKey: ["blast-radius-export", resourceId],
    queryFn: () =>
      apiFetch<{ markdown: string }>(
        `/resources/blast-radius/export?resource_id=${encodeURIComponent(resourceId)}`,
      ),
    enabled: false, // Only fetch on demand
  });
}
