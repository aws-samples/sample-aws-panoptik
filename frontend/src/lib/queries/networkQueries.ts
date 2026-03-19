import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type {
  NetworkTopology,
  NetworkTopologyGraph,
  SecurityGroupSummary,
  VpcSummary,
} from "../../types/network";

export function useVpcList(filters?: {
  account_id?: string;
  region?: string;
}) {
  return useQuery<VpcSummary[]>({
    queryKey: ["network-vpcs", filters],
    queryFn: () => {
      const params = new URLSearchParams();
      if (filters?.account_id) params.set("account_id", filters.account_id);
      if (filters?.region) params.set("region", filters.region);
      const qs = params.toString();
      return apiFetch<VpcSummary[]>(
        `/network/vpcs${qs ? `?${qs}` : ""}`
      );
    },
    refetchInterval: 30_000,
  });
}

export function useVpcTopology(vpcId: string | undefined) {
  return useQuery<NetworkTopology>({
    queryKey: ["network-vpc-topology", vpcId],
    queryFn: () =>
      apiFetch<NetworkTopology>(`/network/vpcs/${encodeURIComponent(vpcId!)}/topology`),
    enabled: !!vpcId,
  });
}

export function useVpcGraph(vpcId: string | undefined) {
  return useQuery<NetworkTopologyGraph>({
    queryKey: ["network-vpc-graph", vpcId],
    queryFn: () =>
      apiFetch<NetworkTopologyGraph>(`/network/vpcs/${encodeURIComponent(vpcId!)}/graph`),
    enabled: !!vpcId,
    refetchInterval: 30_000,
  });
}

export function useSecurityGroupDetail(sgId: string | undefined) {
  return useQuery<SecurityGroupSummary>({
    queryKey: ["network-sg", sgId],
    queryFn: () =>
      apiFetch<SecurityGroupSummary>(`/network/security-groups/${encodeURIComponent(sgId!)}`),
    enabled: !!sgId,
  });
}
