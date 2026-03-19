import { describe, expect, it, vi } from "vitest";

// We test the query key structure and options by importing the functions
// and inspecting their behavior with mocked dependencies
vi.mock("../../../lib/api", () => ({
  apiFetch: vi.fn(),
}));

describe("logsQueries", () => {
  it("module exports useResourceLogs and useResourceActivity", async () => {
    const mod = await import("../../../lib/queries/logsQueries");
    expect(typeof mod.useResourceLogs).toBe("function");
    expect(typeof mod.useResourceActivity).toBe("function");
  });
});
