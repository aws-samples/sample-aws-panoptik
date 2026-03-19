import { describe, expect, it, beforeEach, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { DetailPanel } from "../../../components/panels/DetailPanel";
import { useUiStore } from "../../../stores/uiStore";

// Mock motion to avoid animation issues in tests
vi.mock("motion/react", () => ({
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  motion: {
    div: ({
      children,
      ...props
    }: React.HTMLAttributes<HTMLDivElement> & {
      initial?: unknown;
      animate?: unknown;
      exit?: unknown;
      transition?: unknown;
    }) => {
      const rest = { ...props } as Record<string, unknown>;
      delete rest.initial; delete rest.animate; delete rest.exit; delete rest.transition;
      return <div {...(rest as React.HTMLAttributes<HTMLDivElement>)}>{children}</div>;
    },
  },
}));

// Mock recharts
vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  AreaChart: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Area: () => <div />,
  XAxis: () => <div />,
  YAxis: () => <div />,
  Tooltip: () => <div />,
  CartesianGrid: () => <div />,
  BarChart: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Bar: () => <div />,
}));

// Mock cytoscape
vi.mock("cytoscape", () => ({
  default: () => ({
    on: vi.fn(),
    destroy: vi.fn(),
  }),
}));

function Wrapper({ children }: { children: React.ReactNode }) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

describe("DetailPanel", () => {
  beforeEach(() => {
    useUiStore.setState({
      detailPanelOpen: true,
      detailPanelTab: "metrics",
      selectedResource: "i-0abc123",
    });
  });

  it("renders when open", () => {
    render(
      <Wrapper>
        <DetailPanel
          resourceId="i-0abc123"
          resourceName="test-instance"
          resourceType="AWS::EC2::Instance"
          region="us-east-1"
        />
      </Wrapper>,
    );

    expect(screen.getByTestId("detail-panel")).toBeInTheDocument();
    expect(screen.getByText("test-instance")).toBeInTheDocument();
  });

  it("shows all six tabs", () => {
    render(
      <Wrapper>
        <DetailPanel resourceId="i-0abc123" />
      </Wrapper>,
    );

    expect(screen.getByRole("tab", { name: "Metrics" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Logs" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Activity" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Cost" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Security" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Dependencies" })).toBeInTheDocument();
  });

  it("switches tabs on click", () => {
    render(
      <Wrapper>
        <DetailPanel resourceId="i-0abc123" />
      </Wrapper>,
    );

    fireEvent.click(screen.getByRole("tab", { name: "Security" }));
    expect(useUiStore.getState().detailPanelTab).toBe("security");
  });

  it("does not render when panel is closed", () => {
    useUiStore.setState({ detailPanelOpen: false });

    render(
      <Wrapper>
        <DetailPanel resourceId="i-0abc123" />
      </Wrapper>,
    );

    expect(screen.queryByTestId("detail-panel")).not.toBeInTheDocument();
  });

  it("renders tags when provided", () => {
    render(
      <Wrapper>
        <DetailPanel
          resourceId="i-0abc123"
          tags={{ Name: "test-instance", Environment: "dev" }}
        />
      </Wrapper>,
    );

    expect(screen.getByTestId("tag-bar")).toBeInTheDocument();
  });
});
