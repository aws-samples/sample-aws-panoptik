import { useEffect, useMemo, useRef, useState } from "react";
import {
  useContainerLogs,
  useLogAnalysis,
} from "../../../lib/queries/containerQueries";
import type { EcsContainerDetail } from "../../../types/container";

const ERROR_PATTERN = /\b(ERROR|FATAL|CRITICAL|Traceback|panic:)\b/i;
const WARN_PATTERN = /\b(WARN|WARNING)\b/i;
const SKELETON_WIDTHS = ["60%", "80%", "45%", "70%", "55%"];

type Severity = "ALL" | "ERROR" | "WARN" | "INFO";

const SEVERITY_OPTIONS: Severity[] = ["ALL", "ERROR", "WARN", "INFO"];

function getLogSeverityClass(message: string): string {
  if (ERROR_PATTERN.test(message)) return "text-red-400";
  if (WARN_PATTERN.test(message)) return "text-yellow-400";
  return "text-foreground";
}

function getEntrySeverity(message: string): "ERROR" | "WARN" | "INFO" {
  if (ERROR_PATTERN.test(message)) return "ERROR";
  if (WARN_PATTERN.test(message)) return "WARN";
  return "INFO";
}

interface Props {
  serviceArn: string;
  containers: EcsContainerDetail[];
}

const TIME_RANGES = [
  { label: "1h", hours: 1 },
  { label: "6h", hours: 6 },
  { label: "1d", hours: 24 },
  { label: "7d", hours: 168 },
] as const;

export function ContainerLogViewer({ serviceArn, containers }: Props) {
  const [selectedContainer, setSelectedContainer] = useState(
    containers[0]?.name ?? ""
  );
  const [selectedHours, setSelectedHours] = useState(1);
  const [selectedSeverity, setSelectedSeverity] = useState<Severity>("ALL");
  const [dedupEnabled, setDedupEnabled] = useState(false);
  const [analyzeRequested, setAnalyzeRequested] = useState(false);

  const { data, isLoading } = useContainerLogs(
    serviceArn,
    selectedContainer,
    100,
    selectedHours
  );
  const bottomRef = useRef<HTMLDivElement>(null);

  const errorCount = useMemo(() => {
    if (!data?.entries) return 0;
    return data.entries.filter((e) => ERROR_PATTERN.test(e.message)).length;
  }, [data]);

  const warnCount = useMemo(() => {
    if (!data?.entries) return 0;
    return data.entries.filter((e) => WARN_PATTERN.test(e.message)).length;
  }, [data]);

  const hasIssues = errorCount > 0 || warnCount > 0;

  // Reset analyzeRequested when container or time range changes
  useEffect(() => {
    setAnalyzeRequested(false);
  }, [selectedContainer, selectedHours]);

  useEffect(() => {
    setSelectedHours(1);
  }, [serviceArn, selectedContainer]);

  const {
    data: analysis,
    isLoading: analysisLoading,
  } = useLogAnalysis(serviceArn, selectedContainer, analyzeRequested);

  // Filter entries by severity
  const filteredEntries = useMemo(() => {
    if (!data?.entries) return [];
    if (selectedSeverity === "ALL") return data.entries;
    return data.entries.filter((e) => getEntrySeverity(e.message) === selectedSeverity);
  }, [data, selectedSeverity]);

  // Dedup: collapse consecutive identical INFO messages
  const displayEntries = useMemo(() => {
    if (!dedupEnabled) return filteredEntries.map((e) => ({ ...e, dupCount: 1 }));

    const result: Array<{ timestamp: string; message: string; dupCount: number }> = [];
    for (const entry of filteredEntries) {
      const severity = getEntrySeverity(entry.message);
      const prev = result[result.length - 1];
      if (
        severity === "INFO" &&
        prev &&
        prev.message === entry.message &&
        getEntrySeverity(prev.message) === "INFO"
      ) {
        prev.dupCount++;
      } else {
        result.push({ ...entry, dupCount: 1 });
      }
    }
    return result;
  }, [filteredEntries, dedupEnabled]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [data]);

  return (
    <div data-testid="container-log-viewer">
      <div className="mb-2 flex items-center gap-2">
        <h4 className="font-medium text-foreground">Logs</h4>
        {containers.length > 1 && (
          <select
            value={selectedContainer}
            onChange={(e) => setSelectedContainer(e.target.value)}
            className="rounded border border-border bg-background px-2 py-1 text-xs text-foreground"
            aria-label="Select container"
          >
            {containers.map((c) => (
              <option key={c.name} value={c.name}>
                {c.name}
              </option>
            ))}
          </select>
        )}
        {/* Summary badges */}
        {errorCount > 0 && (
          <span className="rounded-full bg-red-500/20 px-2 py-0.5 text-xs font-medium text-red-400">
            {errorCount} error{errorCount > 1 ? "s" : ""}
          </span>
        )}
        {warnCount > 0 && (
          <span className="rounded-full bg-yellow-500/20 px-2 py-0.5 text-xs font-medium text-yellow-400">
            {warnCount} warning{warnCount > 1 ? "s" : ""}
          </span>
        )}
        {data?.entries && data.entries.length > 0 && !hasIssues && (
          <span className="rounded-full bg-green-500/20 px-2 py-0.5 text-xs font-medium text-green-400">
            No issues
          </span>
        )}
        <div className="ml-auto flex items-center gap-1">
          {TIME_RANGES.map((tr) => (
            <button
              key={tr.label}
              onClick={() => setSelectedHours(tr.hours)}
              className={`rounded px-2 py-0.5 text-xs font-medium transition-colors ${
                selectedHours === tr.hours
                  ? "bg-primary text-primary-foreground"
                  : "bg-muted text-muted-foreground hover:bg-muted/80"
              }`}
              aria-label={`Show logs for last ${tr.label}`}
            >
              {tr.label}
            </button>
          ))}
        </div>
      </div>

      {/* Severity filter buttons + dedup toggle */}
      <div className="mb-2 flex items-center gap-1">
        {SEVERITY_OPTIONS.map((sev) => (
          <button
            key={sev}
            onClick={() => setSelectedSeverity(sev)}
            className={`rounded px-2 py-0.5 text-xs font-medium transition-colors ${
              selectedSeverity === sev
                ? "bg-primary text-primary-foreground"
                : "bg-muted text-muted-foreground hover:bg-muted/80"
            }`}
            aria-label={`Filter by ${sev}`}
          >
            {sev}
          </button>
        ))}
        <div className="ml-2 border-l border-border pl-2">
          <button
            onClick={() => setDedupEnabled((v) => !v)}
            className={`rounded px-2 py-0.5 text-xs font-medium transition-colors ${
              dedupEnabled
                ? "bg-primary text-primary-foreground"
                : "bg-muted text-muted-foreground hover:bg-muted/80"
            }`}
            aria-label={dedupEnabled ? "Disable dedup" : "Enable dedup"}
          >
            Dedup
          </button>
        </div>
      </div>

      <div className="max-h-64 overflow-auto rounded border border-border/50 bg-zinc-950 p-2 font-mono text-xs">
        {isLoading && (
          <div className="space-y-1.5">
            {SKELETON_WIDTHS.map((w, i) => (
              <div key={i} className="h-3 animate-pulse rounded bg-zinc-800" style={{ width: w }} />
            ))}
          </div>
        )}
        {!isLoading && (!data?.entries.length) && (
          <div className="text-muted-foreground">No log entries found</div>
        )}
        {!isLoading && displayEntries.length === 0 && (data?.entries?.length ?? 0) > 0 && (
          <div className="text-muted-foreground">No entries match the selected filter</div>
        )}
        {displayEntries.map((entry, i) => (
          <div key={i} className="flex gap-2 py-0.5">
            <span className="shrink-0 text-muted-foreground">
              {entry.timestamp
                ? new Date(entry.timestamp).toLocaleTimeString()
                : ""}
            </span>
            <span
              className={`whitespace-pre-wrap ${getLogSeverityClass(entry.message)}`}
            >
              {entry.message}
            </span>
            {entry.dupCount > 1 && (
              <span className="shrink-0 rounded bg-zinc-700 px-1.5 py-0 text-[10px] font-medium text-zinc-300">
                x{entry.dupCount}
              </span>
            )}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Manual AI Analysis button */}
      {hasIssues && !analyzeRequested && (
        <div className="mt-2">
          <button
            onClick={() => setAnalyzeRequested(true)}
            className="rounded bg-primary px-3 py-1 text-xs font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            Analyze with AI
          </button>
        </div>
      )}

      {analyzeRequested && (
        <div className="mt-3 rounded border border-red-500/30 bg-red-500/5 p-3">
          <h4 className="mb-2 text-sm font-medium text-red-400">
            AI Error Analysis
          </h4>
          {analysisLoading && (
            <p className="text-xs text-muted-foreground">
              Analyzing errors...
            </p>
          )}
          {analysis && analysis.error_summary && (
            <div className="space-y-2 text-xs">
              <div>
                <span className="font-medium text-foreground">Summary: </span>
                <span className="text-muted-foreground">
                  {analysis.error_summary}
                </span>
              </div>
              {analysis.likely_cause && (
                <div>
                  <span className="font-medium text-foreground">
                    Likely Cause:{" "}
                  </span>
                  <span className="text-muted-foreground">
                    {analysis.likely_cause}
                  </span>
                </div>
              )}
              {analysis.recommended_fix && (
                <div>
                  <span className="font-medium text-foreground">
                    Recommended Fix:{" "}
                  </span>
                  <span className="text-muted-foreground">
                    {analysis.recommended_fix}
                  </span>
                </div>
              )}
            </div>
          )}
          {!analysisLoading && (!analysis || !analysis.error_summary) && (
            <p className="text-xs text-muted-foreground">
              {analysis?.error_count
                ? `${analysis.error_count} error(s) detected but AI analysis unavailable`
                : "No analysis available"}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
