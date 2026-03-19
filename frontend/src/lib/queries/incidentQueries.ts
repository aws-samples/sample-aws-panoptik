import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type {
  Incident,
  IncidentHypothesis,
  IncidentListResponse,
  IncidentStatus,
} from "../../types/incident";

export function useIncidents(params?: {
  status?: string;
  severity?: string;
}) {
  return useQuery<IncidentListResponse>({
    queryKey: ["incidents", params],
    queryFn: () => {
      const searchParams = new URLSearchParams();
      if (params?.status) searchParams.set("status", params.status);
      if (params?.severity) searchParams.set("severity", params.severity);
      const qs = searchParams.toString();
      return apiFetch<IncidentListResponse>(`/incidents${qs ? `?${qs}` : ""}`);
    },
    refetchInterval: 15_000,
  });
}

export function useIncident(id: string | undefined) {
  return useQuery<Incident>({
    queryKey: ["incidents", id],
    queryFn: () => apiFetch<Incident>(`/incidents/${id}`),
    enabled: !!id,
    refetchInterval: 10_000,
  });
}

export function useIncidentHypotheses(id: string | undefined) {
  return useQuery<IncidentHypothesis[]>({
    queryKey: ["incidents", id, "hypotheses"],
    queryFn: () => apiFetch<IncidentHypothesis[]>(`/incidents/${id}/hypotheses`),
    enabled: !!id,
    staleTime: 300_000,
  });
}

export function useUpdateIncidentStatus() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      incidentId,
      status,
    }: {
      incidentId: string;
      status: IncidentStatus;
    }) =>
      apiFetch<Incident>(`/incidents/${incidentId}/status`, {
        method: "POST",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["incidents"] });
    },
  });
}
