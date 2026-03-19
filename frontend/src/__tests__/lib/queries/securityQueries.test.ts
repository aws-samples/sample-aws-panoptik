import { describe, expect, it, vi } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createElement } from "react";

vi.mock("../../../lib/api", () => ({
  apiFetch: vi.fn((url: string) => {
    if (url.startsWith("/security/findings")) {
      return Promise.resolve({
        findings: [],
        total: 0,
        next_offset: null,
      });
    }
    if (url.startsWith("/security/summary")) {
      return Promise.resolve({
        total_findings: 0,
        by_severity: {},
        by_region: {},
        compliance_score: 100,
        trend: [],
      });
    }
    return Promise.reject(new Error("Unknown URL"));
  }),
}));

import {
  useSecurityFindings,
  useSecuritySummary,
  useResourceFindings,
} from "../../../lib/queries/securityQueries";

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return createElement(QueryClientProvider, { client: queryClient }, children);
  };
}

describe("securityQueries", () => {
  it("useSecurityFindings returns data", async () => {
    const { result } = renderHook(() => useSecurityFindings(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBeDefined();
    expect(result.current.data?.findings).toEqual([]);
    expect(result.current.data?.total).toBe(0);
  });

  it("useSecuritySummary returns data", async () => {
    const { result } = renderHook(() => useSecuritySummary(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBeDefined();
    expect(result.current.data?.compliance_score).toBe(100);
  });

  it("useResourceFindings is disabled when null", () => {
    const { result } = renderHook(() => useResourceFindings(null), {
      wrapper: createWrapper(),
    });

    expect(result.current.fetchStatus).toBe("idle");
  });
});
