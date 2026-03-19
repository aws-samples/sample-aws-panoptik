import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { SearchBar } from "../../../components/layout/SearchBar";

function renderWithQuery(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>,
  );
}

describe("SearchBar", () => {
  it("renders search trigger button", () => {
    renderWithQuery(<SearchBar />);
    expect(screen.getByTestId("search-trigger")).toBeInTheDocument();
    expect(screen.getByText("Search...")).toBeInTheDocument();
  });

  it("opens search overlay on click", async () => {
    renderWithQuery(<SearchBar />);
    await userEvent.click(screen.getByTestId("search-trigger"));
    expect(screen.getByTestId("search-overlay")).toBeInTheDocument();
    expect(screen.getByTestId("search-input")).toBeInTheDocument();
  });

  it("shows close button in overlay", async () => {
    renderWithQuery(<SearchBar />);
    await userEvent.click(screen.getByTestId("search-trigger"));
    expect(screen.getByText(/Close/)).toBeInTheDocument();
  });
});
