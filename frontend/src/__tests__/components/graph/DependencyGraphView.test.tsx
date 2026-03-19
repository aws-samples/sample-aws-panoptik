import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { DependencyGraphView } from "../../../components/graph/DependencyGraphView";

// Mock motion
vi.mock("motion/react", () => ({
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

describe("DependencyGraphView", () => {
  it("renders dependency graph view", () => {
    render(
      <Wrapper>
        <DependencyGraphView resourceId="i-0abc123" />
      </Wrapper>,
    );

    expect(screen.getByTestId("dependency-graph-view")).toBeInTheDocument();
  });
});
