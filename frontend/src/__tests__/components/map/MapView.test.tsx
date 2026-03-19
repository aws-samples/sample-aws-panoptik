import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { QueryClientProvider, QueryClient } from "@tanstack/react-query";
import type { RegionSummary } from "../../../types/region";

// Mock maplibre-gl and react-map-gl before imports
vi.mock("maplibre-gl/dist/maplibre-gl.css", () => ({}));
vi.mock("react-map-gl/maplibre", () => {
  const MockMap = ({ children, onLoad, ...rest }: Record<string, unknown>) => {
    // Simulate map load on mount
    if (typeof onLoad === "function") {
      setTimeout(() => (onLoad as () => void)(), 0);
    }
    return <div data-testid="mock-map" {...filterProps(rest)}>{children as React.ReactNode}</div>;
  };
  const Popup = ({ children }: Record<string, unknown>) => <div>{children as React.ReactNode}</div>;
  const Source = ({ children }: Record<string, unknown>) => <div>{children as React.ReactNode}</div>;
  const Layer = () => <div data-testid="mock-layer" />;
  const NavigationControl = () => <div data-testid="mock-nav" />;
  return { default: MockMap, Popup, Source, Layer, NavigationControl };
});

function filterProps(props: Record<string, unknown>) {
  const safe: Record<string, unknown> = {};
  for (const [key, val] of Object.entries(props)) {
    if (typeof val !== "function" && typeof val !== "object") {
      safe[key] = val;
    }
  }
  return safe;
}

import { MapView } from "../../../components/map/MapView";

const testRegions: RegionSummary[] = [
  {
    regionId: "us-east-1",
    regionName: "US East (N. Virginia)",
    resourceCount: 847,
    alarmCount: 3,
    healthStatus: "warning",
    services: [
      { serviceName: "EC2", resourceCount: 312, healthStatus: "healthy" },
      { serviceName: "RDS", resourceCount: 45, healthStatus: "warning" },
    ],
  },
  {
    regionId: "us-west-2",
    regionName: "US West (Oregon)",
    resourceCount: 412,
    alarmCount: 0,
    healthStatus: "healthy",
    services: [
      { serviceName: "EC2", resourceCount: 150, healthStatus: "healthy" },
    ],
  },
];

function wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>;
}

describe("MapView", () => {
  it("renders map container when regions are provided", () => {
    render(
      <MapView regions={testRegions} isLoading={false} onRegionClick={() => {}} />,
      { wrapper },
    );
    expect(screen.getByTestId("map-container")).toBeInTheDocument();
  });

  it("shows skeleton when loading with no data", () => {
    render(
      <MapView regions={undefined} isLoading={true} onRegionClick={() => {}} />,
      { wrapper },
    );
    expect(screen.getByText("Loading map...")).toBeInTheDocument();
  });

  it("renders map even during refresh if regions exist", () => {
    render(
      <MapView regions={testRegions} isLoading={true} onRegionClick={() => {}} />,
      { wrapper },
    );
    expect(screen.getByTestId("map-container")).toBeInTheDocument();
  });
});
