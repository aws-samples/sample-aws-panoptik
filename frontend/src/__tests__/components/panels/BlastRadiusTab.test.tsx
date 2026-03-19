import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { BlastRadiusTab } from "../../../components/panels/detail/BlastRadiusTab";

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>,
  );
}

describe("BlastRadiusTab", () => {
  it("renders analyze button initially", () => {
    renderWithQuery(<BlastRadiusTab resourceId="i-001" />);
    expect(screen.getByTestId("blast-radius-trigger")).toBeInTheDocument();
    expect(screen.getByText("Analyze Blast Radius")).toBeInTheDocument();
  });

  it("shows description text", () => {
    renderWithQuery(<BlastRadiusTab resourceId="i-001" />);
    expect(
      screen.getByText(/Analyze the downstream impact/),
    ).toBeInTheDocument();
  });
});
