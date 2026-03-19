import { useState, useMemo, useEffect } from "react";
import { useResourceLogs } from "../../../lib/queries/logsQueries";
import { Skeleton } from "../../ui/Skeleton";

interface LogsTabProps {
  resourceId: string;
  resourceType?: string;
  resourceName?: string;
}

const SEVERITY_CLASSES: Record<string, string> = {
  error: "text-red-400 bg-red-400/10",
  fatal: "text-red-400 bg-red-400/10",
  critical: "text-red-400 bg-red-400/10",
  warn: "text-yellow-400 bg-yellow-400/10",
  warning: "text-yellow-400 bg-yellow-400/10",
  debug: "text-muted-foreground/60",
  trace: "text-muted-foreground/60",
};

function getSeverityClass(message: string): string {
  const upper = message.toUpperCase();
  if (/\b(ERROR|FATAL|CRITICAL)\b/.test(upper)) return SEVERITY_CLASSES.error;
  if (/\b(WARN|WARNING)\b/.test(upper)) return SEVERITY_CLASSES.warn;
  if (/\b(DEBUG|TRACE)\b/.test(upper)) return SEVERITY_CLASSES.debug;
  return "";
}

function isJson(str: string): boolean {
  return str.trimStart().startsWith("{");
}

function tryFormatJson(str: string): { formatted: string; isJson: boolean } {
  if (!isJson(str)) return { formatted: str, isJson: false };
  try {
    const parsed = JSON.parse(str);
    return { formatted: JSON.stringify(parsed, null, 2), isJson: true };
  } catch {
    return { formatted: str, isJson: false };
  }
}

export function LogsTab({ resourceId, resourceType = "" }: LogsTabProps) {
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [isTabActive, setIsTabActive] = useState(true);

  // Debounce search input
  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search), 300);
    return () => clearTimeout(timer);
  }, [search]);

  // Track tab visibility for polling
  useEffect(() => {
    const handleVisibility = () => {
      setIsTabActive(document.visibilityState === "visible");
    };
    document.addEventListener("visibilitychange", handleVisibility);
    return () => document.removeEventListener("visibilitychange", handleVisibility);
  }, []);

  const { data: logs, isLoading } = useResourceLogs(resourceId, {
    enabled: isTabActive,
    filter: debouncedSearch,
  });

  // Client-side filter for instant results
  const entries = logs?.entries;
  const filteredEntries = useMemo(() => {
    if (!entries) return [];
    if (!search) return entries.slice(0, 500);
    const lower = search.toLowerCase();
    return entries
      .filter((e) => e.message.toLowerCase().includes(lower))
      .slice(0, 500);
  }, [entries, search]);

  if (isLoading) {
    return (
      <div className="space-y-2 p-4" data-testid="logs-tab-loading">
        <Skeleton className="h-8 w-full" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-3/4" />
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-5/6" />
      </div>
    );
  }

  if (!logs?.log_group) {
    return (
      <div className="p-4" data-testid="logs-tab-empty">
        <p className="py-8 text-center text-sm text-muted-foreground">
          No log groups found for this resource type.
          {resourceType && (
            <span className="block mt-1 text-xs">
              Check the CloudWatch console for {resourceType} logs.
            </span>
          )}
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-2 p-4" data-testid="logs-tab">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <h3 className="text-sm font-medium text-foreground">Logs</h3>
          <span className="text-xs text-muted-foreground">{logs.log_group}</span>
        </div>
        <input
          type="text"
          placeholder="Search logs..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="rounded border border-border bg-background px-2 py-1 text-xs text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary"
          aria-label="Search logs"
        />
      </div>

      <div className="max-h-[30vh] overflow-auto rounded border border-border bg-background/50">
        {filteredEntries.length === 0 ? (
          <p className="p-4 text-center text-xs text-muted-foreground">
            No log entries match the current filter.
          </p>
        ) : (
          <div className="divide-y divide-border/50">
            {filteredEntries.map((entry, idx) => {
              const severityClass = getSeverityClass(entry.message);
              const { formatted, isJson: isJsonMsg } = tryFormatJson(entry.message);
              const ts = new Date(entry.timestamp).toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit",
                second: "2-digit",
              });

              return (
                <div
                  key={`${entry.timestamp}-${idx}`}
                  className={`px-3 py-1.5 text-xs ${severityClass}`}
                  data-testid="log-entry"
                >
                  <span className="mr-2 font-mono text-muted-foreground">{ts}</span>
                  {isJsonMsg ? (
                    <pre className="mt-1 whitespace-pre-wrap break-all font-mono text-xs">
                      {formatted}
                    </pre>
                  ) : (
                    <span className="whitespace-pre-wrap break-all">{entry.message}</span>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
