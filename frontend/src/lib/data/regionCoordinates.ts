export interface RegionCoordinate {
  lat: number;
  lng: number;
  name: string;
}

export const regionCoordinates: Record<string, RegionCoordinate> = {
  "us-east-1": { lat: 39.0, lng: -77.5, name: "US East (N. Virginia)" },
  "us-east-2": { lat: 40.4, lng: -82.9, name: "US East (Ohio)" },
  "us-west-1": { lat: 37.4, lng: -121.9, name: "US West (N. California)" },
  "us-west-2": { lat: 45.6, lng: -122.3, name: "US West (Oregon)" },
  "eu-west-1": { lat: 53.3, lng: -6.3, name: "Europe (Ireland)" },
  "eu-west-2": { lat: 51.5, lng: -0.1, name: "Europe (London)" },
  "eu-west-3": { lat: 48.9, lng: 2.3, name: "Europe (Paris)" },
  "eu-central-1": { lat: 50.1, lng: 8.7, name: "Europe (Frankfurt)" },
  "eu-central-2": { lat: 47.37, lng: 8.54, name: "Europe (Zurich)" },
  "eu-north-1": { lat: 59.3, lng: 18.1, name: "Europe (Stockholm)" },
  "eu-south-1": { lat: 45.5, lng: 9.2, name: "Europe (Milan)" },
  "eu-south-2": { lat: 41.65, lng: -0.88, name: "Europe (Spain)" },
  "ap-east-1": { lat: 22.3, lng: 114.2, name: "Asia Pacific (Hong Kong)" },
  "ap-east-2": { lat: 25.03, lng: 121.57, name: "Asia Pacific (Taipei)" },
  "ap-south-1": { lat: 19.1, lng: 72.9, name: "Asia Pacific (Mumbai)" },
  "ap-south-2": { lat: 17.4, lng: 78.5, name: "Asia Pacific (Hyderabad)" },
  "ap-southeast-1": { lat: 1.3, lng: 103.8, name: "Asia Pacific (Singapore)" },
  "ap-southeast-2": { lat: -33.9, lng: 151.2, name: "Asia Pacific (Sydney)" },
  "ap-southeast-3": { lat: -6.2, lng: 106.8, name: "Asia Pacific (Jakarta)" },
  "ap-southeast-4": { lat: -37.8, lng: 145.0, name: "Asia Pacific (Melbourne)" },
  "ap-southeast-5": { lat: 3.1, lng: 101.7, name: "Asia Pacific (Malaysia)" },
  "ap-southeast-6": { lat: -36.85, lng: 174.76, name: "Asia Pacific (Auckland)" },
  "ap-southeast-7": { lat: 13.75, lng: 100.5, name: "Asia Pacific (Bangkok)" },
  "ap-northeast-1": { lat: 35.7, lng: 139.7, name: "Asia Pacific (Tokyo)" },
  "ap-northeast-2": { lat: 37.6, lng: 127.0, name: "Asia Pacific (Seoul)" },
  "ap-northeast-3": { lat: 34.7, lng: 135.5, name: "Asia Pacific (Osaka)" },
  "ca-central-1": { lat: 45.5, lng: -73.6, name: "Canada (Central)" },
  "ca-west-1": { lat: 51.0, lng: -114.1, name: "Canada (Calgary)" },
  "sa-east-1": { lat: -23.5, lng: -46.6, name: "South America (Sao Paulo)" },
  "me-south-1": { lat: 26.1, lng: 50.6, name: "Middle East (Bahrain)" },
  "me-central-1": { lat: 24.5, lng: 54.4, name: "Middle East (UAE)" },
  "mx-central-1": { lat: 20.59, lng: -100.39, name: "Mexico (Queretaro)" },
  "af-south-1": { lat: -33.9, lng: 18.4, name: "Africa (Cape Town)" },
  "il-central-1": { lat: 32.1, lng: 34.8, name: "Israel (Tel Aviv)" },
};
