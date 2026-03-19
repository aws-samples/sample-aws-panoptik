import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { FinOpsPage } from "../../pages/FinOpsPage";

vi.mock("../../lib/api", () => ({
  apiFetch: vi.fn((url: string) => {
    if (url.startsWith("/finops/recommendations")) {
      return Promise.resolve({
        recommendations: [],
        total: 0,
        filtered_total: 0,
      });
    }
    if (url.startsWith("/finops/summary")) {
      return Promise.resolve({
        total_potential_savings: 0,
        realized_savings: 0,
        recommendation_count: 0,
        by_type: [],
        currency: "USD",
        as_of: "",
      });
    }
    return Promise.reject(new Error("Unknown URL"));
  }),
}));

function renderWithProviders() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <FinOpsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("FinOpsPage", () => {
  it("renders page heading", async () => {
    renderWithProviders();
    expect(screen.getByText("FinOps Autopilot")).toBeDefined();
  });

  it("renders filter buttons", async () => {
    renderWithProviders();
    expect(screen.getByText("All Types")).toBeDefined();
    expect(screen.getByText("Right-Sizing")).toBeDefined();
    expect(screen.getByText("Idle Resources")).toBeDefined();
    expect(screen.getByText("RI/SP Coverage")).toBeDefined();
  });

  it("shows empty state when no recommendations", async () => {
    renderWithProviders();
    const emptyState = await screen.findByTestId("empty-state");
    expect(emptyState).toBeDefined();
  });
});
