import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MetricsTab } from "../../../components/panels/detail/MetricsTab";

// Mock recharts
vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  AreaChart: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Area: () => <div />,
  XAxis: () => <div />,
  YAxis: () => <div />,
  Tooltip: () => <div />,
  CartesianGrid: () => <div />,
}));

function Wrapper({ children }: { children: React.ReactNode }) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

describe("MetricsTab", () => {
  it("renders metrics tab after loading", async () => {
    render(
      <Wrapper>
        <MetricsTab resourceId="i-0abc123" />
      </Wrapper>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("metrics-tab")).toBeInTheDocument();
    });
  });

  it("shows time range selector after loading", async () => {
    render(
      <Wrapper>
        <MetricsTab resourceId="i-0abc123" />
      </Wrapper>,
    );

    await waitFor(() => {
      expect(screen.getByRole("group", { name: "Time range" })).toBeInTheDocument();
    });
  });
});
