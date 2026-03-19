export type HealthStatus = "healthy" | "warning" | "critical" | "unknown";

export interface ServiceBreakdown {
  serviceName: string;
  resourceCount: number;
  healthStatus: HealthStatus;
}

export interface RegionSummary {
  regionId: string;
  regionName: string;
  resourceCount: number;
  alarmCount: number;
  healthStatus: HealthStatus;
  services: ServiceBreakdown[];
  dailyCost?: number;
}

export interface RegionResource {
  resourceId: string;
  resourceName: string;
  resourceType: string;
  status: HealthStatus;
  availabilityZone: string;
  alarmDescription?: string;
}
