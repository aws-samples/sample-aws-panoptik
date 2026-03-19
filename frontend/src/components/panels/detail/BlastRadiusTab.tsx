import { useState } from "react";
import { useBlastRadius } from "../../../lib/queries/blastRadiusQueries";
import { apiFetch } from "../../../lib/api";

interface BlastRadiusTabProps {
  resourceId: string;
}

export function BlastRadiusTab({ resourceId }: BlastRadiusTabProps) {
  const [enabled, setEnabled] = useState(false);
  const { data, isLoading } = useBlastRadius(resourceId, enabled);

  const handleExport = async () => {
    try {
      const result = await apiFetch<{ markdown: string }>(
        `/resources/blast-radius/export?resource_id=${encodeURIComponent(resourceId)}`,
      );
      const blob = new Blob([result.markdown], { type: "text/markdown" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `blast-radius-${resourceId}.md`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      // Export failed silently
    }
  };

  if (!enabled) {
    return (
      <div className="flex flex-col items-center justify-center gap-3 p-8" data-testid="blast-radius-tab">
        <p className="text-sm text-muted-foreground">
          Analyze the downstream impact if this resource fails.
        </p>
        <button
          onClick={() => setEnabled(true)}
          className="rounded-md bg-destructive px-4 py-2 text-sm font-medium text-destructive-foreground hover:bg-destructive/90"
          data-testid="blast-radius-trigger"
        >
          Analyze Blast Radius
        </button>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-8" data-testid="blast-radius-tab">
        <p className="text-sm text-muted-foreground animate-pulse">Analyzing blast radius...</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="p-4 text-sm text-muted-foreground" data-testid="blast-radius-tab">
        No blast radius data available.
      </div>
    );
  }

  const severityColor: Record<string, string> = {
    critical: "text-red-500",
    high: "text-orange-500",
    medium: "text-yellow-500",
    low: "text-green-500",
  };

  return (
    <div className="p-4 space-y-4" data-testid="blast-radius-tab">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-foreground">Impact Summary</h3>
        <button
          onClick={() => void handleExport()}
          className="rounded bg-muted px-3 py-1 text-xs text-foreground hover:bg-muted/80"
        >
          Export Markdown
        </button>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <div className="rounded-md border border-border p-3">
          <p className="text-xs text-muted-foreground">Affected Resources</p>
          <p className="text-lg font-bold text-foreground">{data.impact_summary.total_affected}</p>
        </div>
        <div className="rounded-md border border-border p-3">
          <p className="text-xs text-muted-foreground">Severity</p>
          <p className={`text-lg font-bold uppercase ${severityColor[data.impact_summary.severity_score] ?? ""}`}>
            {data.impact_summary.severity_score}
          </p>
        </div>
        <div className="rounded-md border border-border p-3">
          <p className="text-xs text-muted-foreground">Services</p>
          <p className="text-sm text-foreground">
            {data.impact_summary.services_affected.join(", ") || "None"}
          </p>
        </div>
      </div>

      {data.affected_resources.length > 0 && (
        <div>
          <h4 className="text-xs font-medium text-muted-foreground mb-2">Affected Resources</h4>
          <div className="max-h-40 overflow-auto rounded border border-border">
            <table className="w-full text-xs">
              <thead className="bg-muted/50">
                <tr>
                  <th className="px-2 py-1 text-left">Name</th>
                  <th className="px-2 py-1 text-left">Type</th>
                  <th className="px-2 py-1 text-left">Region</th>
                </tr>
              </thead>
              <tbody>
                {data.affected_resources
                  .filter((r) => r.id !== data.root_id)
                  .map((r) => (
                    <tr key={r.id} className="border-t border-border text-red-400">
                      <td className="px-2 py-1">{r.name}</td>
                      <td className="px-2 py-1">{r.resource_type}</td>
                      <td className="px-2 py-1">{r.region}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
