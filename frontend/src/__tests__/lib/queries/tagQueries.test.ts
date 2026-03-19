import { describe, expect, it, vi } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createElement } from "react";

vi.mock("../../../lib/api", () => ({
  apiFetch: vi.fn((url: string) => {
    if (url.startsWith("/tags/compliance")) {
      return Promise.resolve({
        total_resources: 0,
        compliant_resources: 0,
        compliance_percentage: 100,
        missing_tags: {},
      });
    }
    if (url.startsWith("/tags/non-compliant")) {
      return Promise.resolve({
        resources: [],
        total: 0,
        next_offset: null,
      });
    }
    return Promise.reject(new Error("Unknown URL"));
  }),
}));

import {
  useTagCompliance,
  useNonCompliantResources,
} from "../../../lib/queries/tagQueries";

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return createElement(QueryClientProvider, { client: queryClient }, children);
  };
}

describe("tagQueries", () => {
  it("useTagCompliance returns data", async () => {
    const { result } = renderHook(() => useTagCompliance(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBeDefined();
    expect(result.current.data?.compliance_percentage).toBe(100);
  });

  it("useNonCompliantResources returns data", async () => {
    const { result } = renderHook(() => useNonCompliantResources(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true);
    });

    expect(result.current.data).toBeDefined();
    expect(result.current.data?.resources).toEqual([]);
  });
});
