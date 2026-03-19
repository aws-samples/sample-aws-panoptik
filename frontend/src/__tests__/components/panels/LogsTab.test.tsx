import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LogsTab } from "../../../components/panels/detail/LogsTab";

vi.mock("../../../lib/queries/logsQueries", () => ({
  useResourceLogs: vi.fn(),
}));

import { useResourceLogs } from "../../../lib/queries/logsQueries";
const mockUseResourceLogs = vi.mocked(useResourceLogs);

function Wrapper({ children }: { children: React.ReactNode }) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}

describe("LogsTab", () => {
  it("shows loading skeleton", () => {
    mockUseResourceLogs.mockReturnValue({
      data: undefined,
      isLoading: true,
    } as unknown as ReturnType<typeof useResourceLogs>);

    render(
      <Wrapper>
        <LogsTab resourceId="func-123" />
      </Wrapper>,
    );

    expect(screen.getByTestId("logs-tab-loading")).toBeInTheDocument();
  });

  it("shows empty state when no log group", async () => {
    mockUseResourceLogs.mockReturnValue({
      data: { log_group: "", entries: [], next_token: null },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceLogs>);

    render(
      <Wrapper>
        <LogsTab resourceId="func-123" resourceType="AWS::Lambda::Function" />
      </Wrapper>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("logs-tab-empty")).toBeInTheDocument();
    });
    expect(screen.getByText(/No log groups found/)).toBeInTheDocument();
  });

  it("renders log entries with timestamps", async () => {
    mockUseResourceLogs.mockReturnValue({
      data: {
        log_group: "/aws/lambda/my-func",
        entries: [
          {
            timestamp: "2024-01-15T10:30:00Z",
            message: "INFO Starting execution",
            log_stream: "stream-1",
            ingestion_time: "2024-01-15T10:30:01Z",
          },
        ],
        next_token: null,
      },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceLogs>);

    render(
      <Wrapper>
        <LogsTab resourceId="func-123" />
      </Wrapper>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("logs-tab")).toBeInTheDocument();
    });
    expect(screen.getByText(/Starting execution/)).toBeInTheDocument();
  });

  it("highlights ERROR severity in red", async () => {
    mockUseResourceLogs.mockReturnValue({
      data: {
        log_group: "/aws/lambda/my-func",
        entries: [
          {
            timestamp: "2024-01-15T10:30:00Z",
            message: "ERROR Something failed",
            log_stream: "stream-1",
            ingestion_time: "",
          },
        ],
        next_token: null,
      },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceLogs>);

    render(
      <Wrapper>
        <LogsTab resourceId="func-123" />
      </Wrapper>,
    );

    await waitFor(() => {
      const entry = screen.getByTestId("log-entry");
      expect(entry.className).toContain("text-red-400");
    });
  });

  it("highlights WARN severity in yellow", async () => {
    mockUseResourceLogs.mockReturnValue({
      data: {
        log_group: "/aws/lambda/my-func",
        entries: [
          {
            timestamp: "2024-01-15T10:30:00Z",
            message: "WARN Slow response time",
            log_stream: "stream-1",
            ingestion_time: "",
          },
        ],
        next_token: null,
      },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceLogs>);

    render(
      <Wrapper>
        <LogsTab resourceId="func-123" />
      </Wrapper>,
    );

    await waitFor(() => {
      const entry = screen.getByTestId("log-entry");
      expect(entry.className).toContain("text-yellow-400");
    });
  });

  it("pretty-prints JSON messages", async () => {
    const jsonMsg = '{"key": "value", "num": 42}';
    mockUseResourceLogs.mockReturnValue({
      data: {
        log_group: "/aws/lambda/my-func",
        entries: [
          {
            timestamp: "2024-01-15T10:30:00Z",
            message: jsonMsg,
            log_stream: "stream-1",
            ingestion_time: "",
          },
        ],
        next_token: null,
      },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceLogs>);

    render(
      <Wrapper>
        <LogsTab resourceId="func-123" />
      </Wrapper>,
    );

    await waitFor(() => {
      const pre = screen.getByText(/"key"/);
      expect(pre.tagName).toBe("PRE");
    });
  });

  it("filters entries by search text", async () => {
    mockUseResourceLogs.mockReturnValue({
      data: {
        log_group: "/aws/lambda/my-func",
        entries: [
          {
            timestamp: "2024-01-15T10:30:00Z",
            message: "INFO hello world",
            log_stream: "s1",
            ingestion_time: "",
          },
          {
            timestamp: "2024-01-15T10:31:00Z",
            message: "ERROR something broke",
            log_stream: "s1",
            ingestion_time: "",
          },
        ],
        next_token: null,
      },
      isLoading: false,
    } as unknown as ReturnType<typeof useResourceLogs>);

    render(
      <Wrapper>
        <LogsTab resourceId="func-123" />
      </Wrapper>,
    );

    await waitFor(() => {
      expect(screen.getAllByTestId("log-entry")).toHaveLength(2);
    });

    const input = screen.getByLabelText("Search logs");
    fireEvent.change(input, { target: { value: "ERROR" } });

    await waitFor(() => {
      expect(screen.getAllByTestId("log-entry")).toHaveLength(1);
    });
  });
});
