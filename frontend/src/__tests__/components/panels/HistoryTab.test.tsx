import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { HistoryTab } from "../../../components/panels/detail/HistoryTab";

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>,
  );
}

describe("HistoryTab", () => {
  it("renders loading state", () => {
    renderWithQuery(<HistoryTab resourceId="i-001" />);
    expect(screen.getByTestId("history-tab")).toBeInTheDocument();
  });
});
