import { describe, expect, it, vi } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createElement } from "react";

vi.mock("../../../lib/api", () => ({
  apiFetch: vi.fn((url: string) => {
    if (url.startsWith("/finops/recommendations")) {
      return Promise.resolve({
        recommendations: [
          {
            id: "rec-001",
            type: "right-sizing",
            resource_id: "i-0abc123",
            resource_arn: "",
            resource_type: "EC2 Instance",
            region: "us-east-1",
            current_cost: 140.0,
            estimated_savings: 70.0,
            risk_level: "low",
            recommended_action: "Downsize",
            current_config: {},
            recommended_config: {},
            source: "compute-optimizer",
            account_id: "123",
            dismissed: false,
            created_at: "",
          },
        ],
        total: 1,
        filtered_total: 1,
      });
    }
    if (url.startsWith("/finops/summary")) {
      return Promise.resolve({
        total_potential_savings: 4567.89,
        realized_savings: 1200.0,
        recommendation_count: 42,
        by_type: [],
        currency: "USD",
        as_of: "",
      });
    }
    return Promise.reject(new Error("Unknown URL"));
  }),
}));

import {
  useFinOpsRecommendations,
  useFinOpsSummary,
} from "../../../lib/queries/finopsQueries";

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return createElement(QueryClientProvider, { client: queryClient }, children);
  };
}

describe("finopsQueries", () => {
  it("useFinOpsRecommendations returns recommendations", async () => {
    const { result } = renderHook(() => useFinOpsRecommendations(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBeDefined();
    expect(result.current.data?.total).toBe(1);
    expect(result.current.data?.recommendations[0].id).toBe("rec-001");
  });

  it("useFinOpsSummary returns summary data", async () => {
    const { result } = renderHook(() => useFinOpsSummary(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBeDefined();
    expect(result.current.data?.total_potential_savings).toBe(4567.89);
    expect(result.current.data?.currency).toBe("USD");
  });
});
