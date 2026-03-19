import { useQuery, type QueryClient } from "@tanstack/react-query";
import { apiFetch } from "../api";
import type { RegionResource, RegionSummary } from "../../types/region";
import { useUiStore } from "../../stores/uiStore";

interface RawRegionListResponse {
  regions: Record<string, unknown>[];
}

/** Map snake_case API response fields to camelCase RegionSummary. */
function normalizeRegion(r: Record<string, unknown>): RegionSummary {
  const topServices = r.top_services ?? r.services;
  const services = Array.isArray(topServices)
    ? topServices.map((s: unknown) => {
        if (typeof s === "string") {
          return { serviceName: s, resourceCount: 0, healthStatus: "unknown" as const };
        }
        const obj = s as Record<string, unknown>;
        return {
          serviceName: (obj.service_name ?? obj.serviceName ?? "") as string,
          resourceCount: (obj.resource_count ?? obj.resourceCount ?? 0) as number,
          healthStatus: (obj.health_status ?? obj.healthStatus ?? "unknown") as "healthy" | "warning" | "critical" | "unknown",
        };
      })
    : [];

  return {
    regionId: (r.region ?? r.regionId) as string,
    regionName: (r.name ?? r.regionName) as string,
    resourceCount: (r.resource_count ?? r.resourceCount ?? 0) as number,
    alarmCount: (r.alarm_count ?? r.alarmCount ?? 0) as number,
    healthStatus: (r.health_status ?? r.healthStatus ?? "unknown") as RegionSummary["healthStatus"],
    services,
    dailyCost: (r.daily_cost ?? r.dailyCost) as number | undefined,
  };
}

export function useRegions() {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<RegionSummary[]>({
    queryKey: ["regions", accountId],
    queryFn: async () => {
      const params = accountId ? `?account_id=${accountId}` : "";
      const data = await apiFetch<RawRegionListResponse | Record<string, unknown>[]>(`/regions${params}`);
      const raw = Array.isArray(data) ? data : (data.regions ?? []);
      return raw.map(normalizeRegion);
    },
    staleTime: 60_000,
    refetchInterval: 60_000,
  });
}

interface RawResourceListResponse {
  items: Record<string, unknown>[];
  total: number;
  page: number;
}

/** Map snake_case API resource fields to camelCase RegionResource. */
function normalizeResource(r: Record<string, unknown>): RegionResource {
  return {
    resourceId: (r.resource_id ?? r.resourceId ?? "") as string,
    resourceName: (r.name ?? r.resourceName ?? "") as string,
    resourceType: (r.resource_type ?? r.resourceType ?? "") as string,
    status: (r.status ?? "unknown") as RegionResource["status"],
    availabilityZone: (r.availability_zone ?? r.availabilityZone ?? "") as string,
    alarmDescription: (r.alarm_description ?? r.alarmDescription) as string | undefined,
  };
}

function normalizeResources(data: RawResourceListResponse | Record<string, unknown>[]): RegionResource[] {
  const raw = Array.isArray(data) ? data : (data.items ?? []);
  return raw.map(normalizeResource);
}

export function useRegionResources(regionId: string | null) {
  const accountId = useUiStore((s) => s.selectedAccountId);

  return useQuery<RegionResource[]>({
    queryKey: ["regions", regionId, "resources", accountId],
    queryFn: async () => {
      const allResources: RegionResource[] = [];
      let page = 1;
      const pageSize = 200;
      let hasMore = true;

      while (hasMore) {
        const params = new URLSearchParams({
          page: String(page),
          pageSize: String(pageSize),
        });
        if (accountId) params.set("account_id", accountId);

        const data = await apiFetch<RawResourceListResponse>(
          `/regions/${regionId}/resources?${params.toString()}`,
        );
        const items = normalizeResources(data);
        allResources.push(...items);

        const total = data.total ?? 0;
        if (allResources.length >= total || items.length < pageSize) {
          hasMore = false;
        } else {
          page++;
        }
      }

      return allResources;
    },
    enabled: regionId !== null,
    staleTime: 60_000,
  });
}

export function prefetchRegionResources(
  queryClient: QueryClient,
  regionId: string,
) {
  return queryClient.prefetchQuery({
    queryKey: ["regions", regionId, "resources", null],
    queryFn: async () => {
      const allResources: RegionResource[] = [];
      let page = 1;
      const pageSize = 200;
      let hasMore = true;

      while (hasMore) {
        const params = new URLSearchParams({
          page: String(page),
          pageSize: String(pageSize),
        });
        const data = await apiFetch<RawResourceListResponse>(
          `/regions/${regionId}/resources?${params.toString()}`,
        );
        const items = normalizeResources(data);
        allResources.push(...items);

        const total = data.total ?? 0;
        if (allResources.length >= total || items.length < pageSize) {
          hasMore = false;
        } else {
          page++;
        }
      }

      return allResources;
    },
    staleTime: 60_000,
  });
}

export function useRegionTotals(regions: RegionSummary[] | undefined) {
  const safeRegions = Array.isArray(regions) ? regions : [];
  const totalRegions = safeRegions.length;
  const totalResources =
    safeRegions.reduce((sum, r) => sum + r.resourceCount, 0);
  const totalAlarms =
    safeRegions.reduce((sum, r) => sum + r.alarmCount, 0);
  return { totalRegions, totalResources, totalAlarms };
}
