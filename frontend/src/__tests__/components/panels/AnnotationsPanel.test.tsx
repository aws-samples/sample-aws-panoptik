import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AnnotationsPanel } from "../../../components/panels/detail/AnnotationsPanel";

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>,
  );
}

describe("AnnotationsPanel", () => {
  it("renders input for adding notes", () => {
    renderWithQuery(<AnnotationsPanel resourceId="i-001" />);
    expect(screen.getByTestId("annotation-input")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("Add a note...")).toBeInTheDocument();
  });

  it("renders add button", () => {
    renderWithQuery(<AnnotationsPanel resourceId="i-001" />);
    expect(screen.getByText("Add")).toBeInTheDocument();
  });
});
