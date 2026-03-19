import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ResourceTable } from "../../../components/panels/ResourceTable";
import type { RegionResource } from "../../../types/region";

// Mock zustand store
vi.mock("../../../stores/uiStore", () => ({
  useUiStore: (selector: (state: Record<string, unknown>) => unknown) =>
    selector({
      selectedResource: null,
      selectResource: vi.fn(),
    }),
}));

const testResources: RegionResource[] = [
  { resourceId: "i-abc001", resourceName: "web-server-1", resourceType: "EC2", status: "healthy", availabilityZone: "us-east-1a" },
  { resourceId: "i-abc002", resourceName: "web-server-2", resourceType: "EC2", status: "healthy", availabilityZone: "us-east-1b" },
  { resourceId: "rds-001", resourceName: "prod-db-primary", resourceType: "RDS", status: "warning", availabilityZone: "us-east-1a", alarmDescription: "High CPU utilization (92%)" },
  { resourceId: "lambda-001", resourceName: "api-handler", resourceType: "Lambda", status: "healthy", availabilityZone: "us-east-1a" },
  { resourceId: "s3-001", resourceName: "assets-bucket", resourceType: "S3", status: "healthy", availabilityZone: "us-east-1a" },
  { resourceId: "ecs-001", resourceName: "worker-service", resourceType: "ECS", status: "critical", availabilityZone: "us-east-1a", alarmDescription: "Task failures exceeding threshold" },
];

describe("ResourceTable", () => {
  it("renders table with correct columns", () => {
    render(<ResourceTable resources={testResources} isLoading={false} />);
    expect(screen.getByText("Name")).toBeInTheDocument();
    expect(screen.getByText("Type")).toBeInTheDocument();
    expect(screen.getByText("Status")).toBeInTheDocument();
    expect(screen.getByText("AZ")).toBeInTheDocument();
  });

  it("renders resource rows", () => {
    render(<ResourceTable resources={testResources} isLoading={false} />);
    expect(screen.getByText("web-server-1")).toBeInTheDocument();
    expect(screen.getByText("prod-db-primary")).toBeInTheDocument();
  });

  it("sorts on header click", async () => {
    const user = userEvent.setup();
    render(<ResourceTable resources={testResources} isLoading={false} />);
    const nameHeader = screen.getByText("Name");
    await user.click(nameHeader);
    // After clicking, sort indicator should appear
    expect(nameHeader.textContent).toContain("^");
  });

  it("filters by type", async () => {
    const user = userEvent.setup();
    render(<ResourceTable resources={testResources} isLoading={false} />);
    const typeFilter = screen.getByLabelText("Filter by type");
    await user.selectOptions(typeFilter, "RDS");
    // Only RDS resources should be visible
    expect(screen.getByText("prod-db-primary")).toBeInTheDocument();
    expect(screen.queryByText("web-server-1")).not.toBeInTheDocument();
  });

  it("shows skeleton when loading", () => {
    render(<ResourceTable resources={[]} isLoading={true} />);
    const skeletons = screen.getAllByRole("status");
    expect(skeletons.length).toBeGreaterThan(0);
  });
});
