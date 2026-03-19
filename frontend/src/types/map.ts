export interface MapViewState {
  longitude: number;
  latitude: number;
  zoom: number;
}

export interface RegionMarkerProps {
  regionId: string;
  latitude: number;
  longitude: number;
  resourceCount: number;
  alarmCount: number;
  healthStatus: string;
  regionName: string;
}

export interface TooltipData {
  regionName: string;
  resourceCount: number;
  alarmCount: number;
  longitude: number;
  latitude: number;
  dailyCost?: number;
  findingCount?: number;
}
