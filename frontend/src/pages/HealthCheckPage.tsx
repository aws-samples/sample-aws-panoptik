import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import type { HealthResponse } from "../types";

export function HealthCheckPage() {
  const { data, isLoading, isError, error } = useQuery<HealthResponse>({
    queryKey: ["health"],
    queryFn: () => apiFetch<HealthResponse>("/health"),
    refetchInterval: 10000,
  });

  return (
    <div className="mx-auto max-w-lg">
      <h2 className="mb-6 text-2xl font-bold">Health Check</h2>
      {isLoading && (
        <div className="rounded border border-border bg-muted p-4">
          <p className="text-muted-foreground">Checking backend health...</p>
        </div>
      )}
      {isError && (
        <div className="rounded border border-red-800 bg-red-950 p-4">
          <p className="font-medium text-red-400">Backend unreachable</p>
          <p className="mt-1 text-sm text-red-300">
            {error instanceof Error ? error.message : "Unknown error"}
          </p>
        </div>
      )}
      {data && (
        <div className="rounded border border-border bg-muted p-4">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Status</span>
              <span
                className={
                  data.status === "healthy" ? "text-green-400" : "text-yellow-400"
                }
              >
                {data.status}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Redis</span>
              <span
                className={
                  data.redis === "connected" ? "text-green-400" : "text-yellow-400"
                }
              >
                {data.redis}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
