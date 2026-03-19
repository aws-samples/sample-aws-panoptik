import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ActivityTab } from "../../../components/panels/detail/ActivityTab";

vi.mock("../../../lib/queries/logsQueries", () => ({
  useResourceActivity: vi.fn(),
}));

import { useResourceActivity } from "../../../lib/queries/logsQueries";
const mockUseResourceActivity = vi.mocked(useResourceActivity);

function Wrapper({ children }: { children: React.ReactNode }) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

describe("ActivityTab", () => {
  it("shows loading skeleton", () => {
    mockUseResourceActivity.mockReturnValue({
      data: undefined,
      isLoading: true,
    } as unknown as ReturnType<typeof useResourceActivity>);

    render(
      <Wrapper>
        <ActivityTab resourceId="i-0abc123" />
      </Wrapper>,
    );

    expect(screen.getByTestId("activity-tab-loading")).toBeInTheDocument();
  });

  it("shows empty state", async () => {
    mockUseResourceActivity.mockReturnValue({
      data: { resource_id: "i-0abc123", events: [], cached_at: null },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceActivity>);

    render(
      <Wrapper>
        <ActivityTab resourceId="i-0abc123" />
      </Wrapper>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("activity-empty")).toBeInTheDocument();
    });
    expect(screen.getByText(/No recent activity/)).toBeInTheDocument();
  });

  it("renders activity events", async () => {
    mockUseResourceActivity.mockReturnValue({
      data: {
        resource_id: "i-0abc123",
        events: [
          {
            event_name: "StopInstances",
            event_time: new Date().toISOString(),
            username: "admin",
            source_ip: "10.0.0.1",
            event_source: "ec2.amazonaws.com",
            read_only: false,
            error_code: null,
            error_message: null,
          },
        ],
        cached_at: null,
      },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceActivity>);

    render(
      <Wrapper>
        <ActivityTab resourceId="i-0abc123" />
      </Wrapper>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("activity-event")).toBeInTheDocument();
    });
    expect(screen.getByText("StopInstances")).toBeInTheDocument();
    expect(screen.getByText("admin")).toBeInTheDocument();
  });

  it("shows error badge for error events", async () => {
    mockUseResourceActivity.mockReturnValue({
      data: {
        resource_id: "i-0abc123",
        events: [
          {
            event_name: "RunInstances",
            event_time: new Date().toISOString(),
            username: "user",
            source_ip: "",
            event_source: "ec2.amazonaws.com",
            read_only: false,
            error_code: "UnauthorizedAccess",
            error_message: "Not authorized",
          },
        ],
        cached_at: null,
      },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceActivity>);

    render(
      <Wrapper>
        <ActivityTab resourceId="i-0abc123" />
      </Wrapper>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("error-badge")).toBeInTheDocument();
    });
    expect(screen.getByText("UnauthorizedAccess")).toBeInTheDocument();
  });

  it("changes day range on button click", async () => {
    mockUseResourceActivity.mockReturnValue({
      data: { resource_id: "i-0abc123", events: [], cached_at: null },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceActivity>);

    render(
      <Wrapper>
        <ActivityTab resourceId="i-0abc123" />
      </Wrapper>,
    );

    const btn30d = screen.getByText("30d");
    fireEvent.click(btn30d);

    // The mock should be called with the new days value
    await waitFor(() => {
      expect(mockUseResourceActivity).toHaveBeenCalledWith("i-0abc123", 30);
    });
  });
});
