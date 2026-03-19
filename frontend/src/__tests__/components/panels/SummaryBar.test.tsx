import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SummaryBar } from "../../../components/panels/SummaryBar";

describe("SummaryBar", () => {
  it("displays formatted totals", () => {
    render(
      <SummaryBar
        totalRegions={8}
        totalResources={2179}
        totalAlarms={6}
        isLoading={false}
      />,
    );
    expect(screen.getByText("8")).toBeInTheDocument();
    expect(screen.getByText("2,179")).toBeInTheDocument();
    expect(screen.getByText("6")).toBeInTheDocument();
  });

  it("shows skeleton when loading", () => {
    render(
      <SummaryBar
        totalRegions={0}
        totalResources={0}
        totalAlarms={0}
        isLoading={true}
      />,
    );
    const skeletons = screen.getAllByRole("status");
    expect(skeletons.length).toBe(3);
  });

  it("highlights alarm count in red when > 0", () => {
    render(
      <SummaryBar
        totalRegions={1}
        totalResources={100}
        totalAlarms={3}
        isLoading={false}
      />,
    );
    const alarmCount = screen.getByText("3");
    expect(alarmCount.className).toContain("text-critical");
  });

  it("does not highlight alarm count when 0", () => {
    render(
      <SummaryBar
        totalRegions={1}
        totalResources={100}
        totalAlarms={0}
        isLoading={false}
      />,
    );
    const alarmCount = screen.getByText("0");
    expect(alarmCount.className).not.toContain("text-critical");
  });
});
