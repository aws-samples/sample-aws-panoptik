import type { DriftChangeType, ResourceDrift } from "../../../types/drift";
import { useResourceDiff } from "../../../lib/queries/driftQueries";

interface DriftDiffViewerProps {
  resource: ResourceDrift;
  onClose: () => void;
}

function DiffLine({
  line,
  changeType,
}: {
  line: string;
  changeType: "add" | "remove" | "modify" | "none";
}) {
  const bgClass = {
    add: "bg-green-500/20 border-l-2 border-green-500",
    remove: "bg-red-500/20 border-l-2 border-red-500",
    modify: "bg-yellow-500/20 border-l-2 border-yellow-500",
    none: "",
  }[changeType];

  return (
    <div className={`px-2 font-mono text-xs leading-5 ${bgClass}`}>{line}</div>
  );
}

/**
 * Build a set of line indices that differ between two JSON strings.
 * Compares line-by-line; any line that differs (or only exists in one side) is marked.
 */
function buildDiffLineSet(
  declaredLines: string[],
  actualLines: string[],
): { declaredDiffs: Set<number>; actualDiffs: Set<number> } {
  const declaredDiffs = new Set<number>();
  const actualDiffs = new Set<number>();
  const maxLen = Math.max(declaredLines.length, actualLines.length);

  for (let i = 0; i < maxLen; i++) {
    const dLine = i < declaredLines.length ? declaredLines[i] : undefined;
    const aLine = i < actualLines.length ? actualLines[i] : undefined;

    if (dLine !== aLine) {
      if (dLine !== undefined) declaredDiffs.add(i);
      if (aLine !== undefined) actualDiffs.add(i);
    }
  }

  return { declaredDiffs, actualDiffs };
}

function JsonPanel({
  title,
  lines,
  diffLines,
  side,
  hasDiffs,
}: {
  title: string;
  lines: string[];
  diffLines: Set<number>;
  side: "declared" | "actual";
  hasDiffs: boolean;
}) {
  const MAX_LINES = 10_000;

  return (
    <div className="flex-1 overflow-auto">
      <div className="sticky top-0 border-b border-border bg-card px-3 py-2 text-xs font-medium text-muted-foreground">
        {title}
      </div>
      <div className="p-1">
        {lines.slice(0, MAX_LINES).map((line, i) => {
          let diffType: "add" | "remove" | "modify" | "none" = "none";
          if (hasDiffs && diffLines.has(i)) {
            diffType = side === "actual" ? "add" : side === "declared" ? "remove" : "modify";
          }
          return (
            <DiffLine
              key={i}
              line={line}
              changeType={diffType}
            />
          );
        })}
        {lines.length > MAX_LINES && (
          <div className="px-2 py-2 text-xs text-muted-foreground">
            ... truncated ({lines.length - MAX_LINES} more lines)
          </div>
        )}
      </div>
    </div>
  );
}

export function DriftDiffViewer({ resource, onClose }: DriftDiffViewerProps) {
  const { data: diff, isLoading } = useResourceDiff(resource.resource_id);

  const declaredData = diff?.declared ?? resource.expected_properties;
  const actualData = diff?.actual ?? resource.actual_properties;
  const declaredLines = JSON.stringify(declaredData, null, 2).split("\n");
  const actualLines = JSON.stringify(actualData, null, 2).split("\n");
  const { declaredDiffs, actualDiffs } = buildDiffLineSet(declaredLines, actualLines);
  const hasDiffs = resource.property_differences.length > 0 || declaredDiffs.size > 0;

  const changeTypeBadge: Record<DriftChangeType, string> = {
    ADD: "bg-green-500/10 text-green-500",
    REMOVE: "bg-red-500/10 text-red-500",
    NOT_EQUAL: "bg-yellow-500/10 text-yellow-500",
  };

  return (
    <div className="rounded-lg border border-border bg-card" data-testid="drift-diff-viewer">
      <div className="flex items-center justify-between border-b border-border px-4 py-3">
        <div>
          <h3 className="text-sm font-semibold text-foreground">
            {resource.logical_id}
          </h3>
          <div className="mt-0.5 flex gap-3 text-xs text-muted-foreground">
            <span>{resource.resource_type}</span>
            <span>{resource.stack_name}</span>
            {resource.detected_at && (
              <span>
                Detected: {new Date(resource.detected_at).toLocaleString()}
              </span>
            )}
          </div>
        </div>
        <button
          onClick={onClose}
          className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
          aria-label="Close diff viewer"
        >
          &times;
        </button>
      </div>

      {resource.property_differences.length > 0 && (
        <div className="border-b border-border px-4 py-2">
          <p className="text-xs font-medium text-muted-foreground mb-1">
            Changed attributes ({resource.property_differences.length}):
          </p>
          <div className="flex flex-wrap gap-1">
            {resource.property_differences.map((pd) => (
              <span
                key={pd.path}
                className={`inline-flex rounded px-1.5 py-0.5 text-xs ${changeTypeBadge[pd.change_type]}`}
              >
                {pd.path}
                {pd.change_type === "NOT_EQUAL" && (
                  <span className="ml-1 text-muted-foreground">
                    {pd.expected} → {pd.actual}
                  </span>
                )}
              </span>
            ))}
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="flex h-64 items-center justify-center">
          <span className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-primary border-t-transparent" />
        </div>
      ) : (
        <div className="flex divide-x divide-border" style={{ maxHeight: "60vh" }}>
          <JsonPanel
            title="Declared (CloudFormation)"
            lines={declaredLines}
            diffLines={declaredDiffs}
            side="declared"
            hasDiffs={hasDiffs}
          />
          <JsonPanel
            title="Actual (Live)"
            lines={actualLines}
            diffLines={actualDiffs}
            side="actual"
            hasDiffs={hasDiffs}
          />
        </div>
      )}
    </div>
  );
}
