import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RegionSummaryPanel } from "../../../components/panels/RegionSummaryPanel";
import type { RegionResource, RegionSummary } from "../../../types/region";

// Mock zustand store
vi.mock("../../../stores/uiStore", () => ({
  useUiStore: (selector: (state: Record<string, unknown>) => unknown) =>
    selector({
      selectedResource: null,
      selectResource: vi.fn(),
    }),
}));

const testRegion: RegionSummary = {
  regionId: "us-east-1",
  regionName: "US East (N. Virginia)",
  resourceCount: 847,
  alarmCount: 3,
  healthStatus: "warning",
  services: [
    { serviceName: "EC2", resourceCount: 312, healthStatus: "healthy" },
    { serviceName: "RDS", resourceCount: 45, healthStatus: "warning" },
    { serviceName: "Lambda", resourceCount: 230, healthStatus: "healthy" },
    { serviceName: "S3", resourceCount: 180, healthStatus: "healthy" },
    { serviceName: "DynamoDB", resourceCount: 80, healthStatus: "healthy" },
  ],
};

const testResources: RegionResource[] = [
  { resourceId: "i-abc001", resourceName: "web-server-1", resourceType: "EC2", status: "healthy", availabilityZone: "us-east-1a" },
  { resourceId: "rds-001", resourceName: "prod-db-primary", resourceType: "RDS", status: "warning", availabilityZone: "us-east-1a", alarmDescription: "High CPU utilization (92%)" },
  { resourceId: "lambda-001", resourceName: "api-handler", resourceType: "Lambda", status: "healthy", availabilityZone: "us-east-1a" },
  { resourceId: "rds-002", resourceName: "analytics-db", resourceType: "RDS", status: "warning", availabilityZone: "us-east-1b", alarmDescription: "Storage space below 10%" },
  { resourceId: "ecs-001", resourceName: "worker-service", resourceType: "ECS", status: "critical", availabilityZone: "us-east-1a", alarmDescription: "Task failures exceeding threshold" },
];

describe("RegionSummaryPanel", () => {
  it("renders region name and ID", () => {
    render(
      <RegionSummaryPanel
        region={testRegion}
        resources={testResources}
        resourcesLoading={false}
        onBack={() => {}}
      />,
    );
    expect(screen.getByText("US East (N. Virginia)")).toBeInTheDocument();
    expect(screen.getByText("us-east-1")).toBeInTheDocument();
  });

  it("renders service cards", () => {
    render(
      <RegionSummaryPanel
        region={testRegion}
        resources={testResources}
        resourcesLoading={false}
        onBack={() => {}}
      />,
    );
    expect(screen.getAllByText("EC2").length).toBeGreaterThan(0);
    expect(screen.getAllByText("RDS").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Lambda").length).toBeGreaterThan(0);
  });

  it("renders back button", () => {
    render(
      <RegionSummaryPanel
        region={testRegion}
        resources={testResources}
        resourcesLoading={false}
        onBack={() => {}}
      />,
    );
    expect(screen.getByLabelText("Back to global view")).toBeInTheDocument();
  });

  it("shows alarm list for resources with alarms", () => {
    render(
      <RegionSummaryPanel
        region={testRegion}
        resources={testResources}
        resourcesLoading={false}
        onBack={() => {}}
      />,
    );
    expect(screen.getByText(/Active Alarms/)).toBeInTheDocument();
  });
});
