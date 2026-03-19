import { describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { RecommendationsTable } from "../../../components/finops/RecommendationsTable";
import type { Recommendation } from "../../../types/finops";

const sampleRecs: Recommendation[] = [
  {
    id: "rec-001",
    type: "right-sizing",
    resource_id: "i-0abc123",
    resource_arn: "arn:aws:ec2:us-east-1:123:instance/i-0abc123",
    resource_type: "EC2 Instance",
    region: "us-east-1",
    current_cost: 140.0,
    estimated_savings: 70.0,
    risk_level: "low",
    recommended_action: "Downsize from m5.xlarge to m5.large",
    current_config: { instance_type: "m5.xlarge" },
    recommended_config: { instance_type: "m5.large" },
    source: "compute-optimizer",
    account_id: "123456789012",
    dismissed: false,
    created_at: "2026-03-11T00:00:00Z",
  },
  {
    id: "rec-002",
    type: "idle",
    resource_id: "i-0def456",
    resource_arn: "",
    resource_type: "EC2 Instance",
    region: "us-west-2",
    current_cost: 50.0,
    estimated_savings: 50.0,
    risk_level: "medium",
    recommended_action: "Terminate idle instance",
    current_config: {},
    recommended_config: {},
    source: "trusted-advisor",
    account_id: "123456789012",
    dismissed: false,
    created_at: "2026-03-11T00:00:00Z",
  },
];

describe("RecommendationsTable", () => {
  it("renders table with recommendations", () => {
    render(
      <RecommendationsTable
        recommendations={sampleRecs}
        onSelect={vi.fn()}
        onDismiss={vi.fn()}
        isDismissing={false}
      />,
    );

    expect(screen.getByTestId("recommendations-table")).toBeDefined();
    expect(screen.getByText("i-0abc123")).toBeDefined();
    expect(screen.getByText("i-0def456")).toBeDefined();
  });

  it("shows empty state when no recommendations", () => {
    render(
      <RecommendationsTable
        recommendations={[]}
        onSelect={vi.fn()}
        onDismiss={vi.fn()}
        isDismissing={false}
      />,
    );

    expect(screen.getByTestId("empty-state")).toBeDefined();
  });

  it("calls onSelect when row is clicked", () => {
    const onSelect = vi.fn();
    render(
      <RecommendationsTable
        recommendations={sampleRecs}
        onSelect={onSelect}
        onDismiss={vi.fn()}
        isDismissing={false}
      />,
    );

    fireEvent.click(screen.getByText("i-0abc123"));
    expect(onSelect).toHaveBeenCalledWith(sampleRecs[0]);
  });

  it("calls onDismiss when dismiss button is clicked", () => {
    const onDismiss = vi.fn();
    render(
      <RecommendationsTable
        recommendations={sampleRecs}
        onSelect={vi.fn()}
        onDismiss={onDismiss}
        isDismissing={false}
      />,
    );

    const dismissButtons = screen.getAllByText("Dismiss");
    fireEvent.click(dismissButtons[0]);
    expect(onDismiss).toHaveBeenCalledWith(sampleRecs[0]);
  });

  it("displays type badges correctly", () => {
    render(
      <RecommendationsTable
        recommendations={sampleRecs}
        onSelect={vi.fn()}
        onDismiss={vi.fn()}
        isDismissing={false}
      />,
    );

    expect(screen.getByText("Right-Sizing")).toBeDefined();
    expect(screen.getByText("Idle")).toBeDefined();
  });
});
