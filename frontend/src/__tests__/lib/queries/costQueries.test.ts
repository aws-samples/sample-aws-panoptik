import { describe, expect, it, vi } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createElement } from "react";

vi.mock("../../../lib/api", () => ({
  apiFetch: vi.fn((url: string) => {
    if (url.startsWith("/costs/summary")) {
      return Promise.resolve({
        total_daily: 0,
        total_monthly: 0,
        currency: "USD",
        by_service: [],
        by_region: [],
        as_of: "",
      });
    }
    if (url.startsWith("/costs/trend")) {
      return Promise.resolve({
        period: "30d",
        data_points: [],
        currency: "USD",
      });
    }
    return Promise.reject(new Error("Unknown URL"));
  }),
}));

import { useCostSummary, useCostTrend } from "../../../lib/queries/costQueries";

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return createElement(QueryClientProvider, { client: queryClient }, children);
  };
}

describe("costQueries", () => {
  it("useCostSummary returns data", async () => {
    const { result } = renderHook(() => useCostSummary(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBeDefined();
    expect(result.current.data?.currency).toBe("USD");
  });

  it("useCostTrend returns trend data", async () => {
    const { result } = renderHook(() => useCostTrend("30d"), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBeDefined();
    expect(result.current.data?.period).toBe("30d");
  });
});
