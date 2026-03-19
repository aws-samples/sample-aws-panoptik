import { useState, useEffect } from "react";
import { useSecurityFindings, useSecuritySummary } from "../lib/queries/securityQueries";
import { useTagCompliance, useNonCompliantResources } from "../lib/queries/tagQueries";
import { cn } from "../lib/utils";

type Tab = "findings" | "tags";
const PAGE_SIZE = 50;

const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: "bg-red-500",
  HIGH: "bg-orange-500",
  MEDIUM: "bg-yellow-500",
  LOW: "bg-blue-500",
  INFORMATIONAL: "bg-gray-500",
};

export function SecurityDashboardPage() {
  const [activeTab, setActiveTab] = useState<Tab>("findings");
  const [severityFilter, setSeverityFilter] = useState<string>("");
  const [sourceFilter, setSourceFilter] = useState<string>("");
  const [regionFilter, setRegionFilter] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [offset, setOffset] = useState(0);

  useEffect(() => { setOffset(0); }, [severityFilter, sourceFilter, regionFilter, statusFilter]);

  const { data: summary, isLoading: summaryLoading } = useSecuritySummary();
  const { data: findingsData, isLoading: findingsLoading } = useSecurityFindings({
    severity: severityFilter || undefined,
    source: sourceFilter || undefined,
    region: regionFilter || undefined,
    status: statusFilter || undefined,
    limit: PAGE_SIZE,
    offset,
  });
  const { data: tagCompliance, isLoading: tagsLoading } = useTagCompliance();
  const { data: nonCompliant } = useNonCompliantResources({ limit: 50 });

  return (
    <div className="h-full overflow-auto p-6" data-testid="security-dashboard">
      <h1 className="mb-6 text-2xl font-bold text-foreground">Security Dashboard</h1>

      {/* Security Hub Warning — only show if no findings at all */}
      {!summaryLoading && summary && !summary.security_hub_enabled && summary.total_findings === 0 && (
        <div className="mb-6 rounded-lg border border-yellow-500/30 bg-yellow-500/10 px-4 py-3">
          <p className="text-sm font-medium text-yellow-400">
            Security Hub is not enabled
          </p>
          <p className="mt-1 text-xs text-yellow-400/70">
            Enable AWS Security Hub to get compliance scoring, security findings, and best-practice checks.
            Without Security Hub, the compliance score and findings below are not available.
          </p>
        </div>
      )}

      {/* Summary Cards */}
      <div className="mb-6 grid grid-cols-1 gap-4 md:grid-cols-4">
        <div className="rounded-lg border border-border bg-card p-4">
          <p className="text-sm text-muted-foreground">Security Hub Score</p>
          <p className="text-xs text-muted-foreground">(based on active findings)</p>
          <p
            className={cn(
              "text-3xl font-bold",
              summaryLoading
                ? "text-muted-foreground"
                : (!summary?.security_hub_enabled && summary?.total_findings === 0)
                  ? "text-muted-foreground"
                  : (summary?.compliance_score ?? 0) >= 80
                    ? "text-green-500"
                    : (summary?.compliance_score ?? 0) >= 50
                      ? "text-yellow-500"
                      : "text-red-500",
            )}
          >
            {summaryLoading
              ? "..."
              : (!summary?.security_hub_enabled && summary?.total_findings === 0)
                ? "N/A"
                : `${summary?.compliance_score ?? 0}%`}
          </p>
        </div>
        <div className="rounded-lg border border-border bg-card p-4">
          <p className="text-sm text-muted-foreground">Total Findings</p>
          <p className="text-3xl font-bold text-foreground">
            {summaryLoading
              ? "..."
              : (!summary?.security_hub_enabled && summary?.total_findings === 0)
                ? "N/A"
                : (summary?.total_findings ?? 0)}
          </p>
        </div>
        <div className="rounded-lg border border-border bg-card p-4">
          <p className="text-sm text-muted-foreground">Critical</p>
          <p className="text-3xl font-bold text-red-500">
            {summaryLoading
              ? "..."
              : (!summary?.security_hub_enabled && summary?.total_findings === 0)
                ? "N/A"
                : (summary?.by_severity?.CRITICAL ?? 0)}
          </p>
        </div>
        <div className="rounded-lg border border-border bg-card p-4">
          <p className="text-sm text-muted-foreground">Tag Compliance</p>
          <p
            className={cn(
              "text-3xl font-bold",
              tagsLoading
                ? "text-muted-foreground"
                : !tagCompliance
                  ? "text-muted-foreground"
                  : tagCompliance.compliance_percentage >= 80
                    ? "text-green-500"
                    : "text-yellow-500",
            )}
          >
            {tagsLoading ? "..." : !tagCompliance ? "N/A" : `${tagCompliance.compliance_percentage}%`}
          </p>
        </div>
      </div>

      {/* Severity Breakdown */}
      {summary && !summaryLoading && (
        <div className="mb-6 flex gap-2">
          {Object.entries(summary.by_severity)
            .sort(([a], [b]) => {
              const order = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"];
              return order.indexOf(a) - order.indexOf(b);
            })
            .map(([sev, count]) => (
              <div key={sev} className="flex items-center gap-1.5">
                <span className={cn("inline-block h-3 w-3 rounded-full", SEVERITY_COLORS[sev] ?? "bg-gray-500")} />
                <span className="text-xs text-muted-foreground">
                  {sev}: {count}
                </span>
              </div>
            ))}
        </div>
      )}

      {/* Tabs */}
      <div className="mb-4 flex gap-4 border-b border-border">
        <button
          onClick={() => setActiveTab("findings")}
          className={cn(
            "pb-2 text-sm font-medium",
            activeTab === "findings"
              ? "border-b-2 border-primary text-foreground"
              : "text-muted-foreground hover:text-foreground",
          )}
        >
          Security Findings
        </button>
        <button
          onClick={() => setActiveTab("tags")}
          className={cn(
            "pb-2 text-sm font-medium",
            activeTab === "tags"
              ? "border-b-2 border-primary text-foreground"
              : "text-muted-foreground hover:text-foreground",
          )}
        >
          Tag Compliance
        </button>
      </div>

      {/* Findings Tab */}
      {activeTab === "findings" && (
        <div>
          {/* Filter Bar */}
          <div className="flex flex-wrap items-center gap-2 mb-4">
            <span className="text-xs text-muted-foreground">Filters:</span>
            <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)}
              className="rounded border border-border bg-background px-2 py-1 text-xs text-foreground">
              <option value="">All Severities</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="MEDIUM">Medium</option>
              <option value="LOW">Low</option>
              <option value="INFORMATIONAL">Informational</option>
            </select>
            <select value={sourceFilter} onChange={(e) => setSourceFilter(e.target.value)}
              className="rounded border border-border bg-background px-2 py-1 text-xs text-foreground">
              <option value="">All Sources</option>
              <option value="SecurityHub">Security Hub</option>
              <option value="GuardDuty">GuardDuty</option>
            </select>
            <select value={regionFilter} onChange={(e) => setRegionFilter(e.target.value)}
              className="rounded border border-border bg-background px-2 py-1 text-xs text-foreground">
              <option value="">All Regions</option>
              {summary?.by_region && Object.keys(summary.by_region).sort().map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded border border-border bg-background px-2 py-1 text-xs text-foreground">
              <option value="">All Statuses</option>
              <option value="ACTIVE">Active</option>
              <option value="ARCHIVED">Archived</option>
              <option value="RESOLVED">Resolved</option>
            </select>
          </div>

          {findingsLoading ? (
            <p className="py-8 text-center text-sm text-muted-foreground">Loading findings...</p>
          ) : !findingsData?.findings.length ? (
            <p className="py-8 text-center text-sm text-muted-foreground">
              {summary && !summary.security_hub_enabled && summary.total_findings === 0
                ? "Security Hub is not enabled. Enable it in the AWS Console to view security findings."
                : "No security findings found."}
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-muted-foreground">
                    <th className="px-3 py-2">Severity</th>
                    <th className="px-3 py-2">Title</th>
                    <th className="px-3 py-2">Source</th>
                    <th className="px-3 py-2">Region</th>
                    <th className="px-3 py-2">Status</th>
                    <th className="px-3 py-2">Created</th>
                  </tr>
                </thead>
                <tbody>
                  {findingsData.findings.map((f) => (
                    <tr key={f.finding_id} className="border-b border-border/50">
                      <td className="px-3 py-2">
                        <span
                          className={cn(
                            "inline-block rounded px-2 py-0.5 text-xs font-medium text-white",
                            SEVERITY_COLORS[f.severity] ?? "bg-gray-500",
                          )}
                        >
                          {f.severity}
                        </span>
                      </td>
                      <td className="max-w-[300px] truncate px-3 py-2 text-foreground">
                        {f.title}
                      </td>
                      <td className="px-3 py-2 text-muted-foreground">{f.source}</td>
                      <td className="px-3 py-2 text-muted-foreground">{f.region}</td>
                      <td className="px-3 py-2 text-muted-foreground">{f.status}</td>
                      <td className="px-3 py-2 text-muted-foreground">
                        {f.created_at ? new Date(f.created_at).toLocaleDateString() : ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="flex items-center justify-between mt-4 text-xs text-muted-foreground">
                <span>
                  Showing {offset + 1}-{Math.min(offset + PAGE_SIZE, findingsData.total)} of {findingsData.total}
                </span>
                <div className="flex gap-2">
                  <button disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                    className="px-2 py-1 rounded border border-border disabled:opacity-50 hover:bg-accent">
                    Prev
                  </button>
                  <button disabled={offset + PAGE_SIZE >= findingsData.total} onClick={() => setOffset(offset + PAGE_SIZE)}
                    className="px-2 py-1 rounded border border-border disabled:opacity-50 hover:bg-accent">
                    Next
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tag Compliance Tab */}
      {activeTab === "tags" && (
        <div>
          {tagsLoading ? (
            <p className="py-8 text-center text-sm text-muted-foreground">Loading tag compliance...</p>
          ) : (
            <>
              {/* Missing tags breakdown */}
              {tagCompliance && Object.keys(tagCompliance.missing_tags).length > 0 && (
                <div className="mb-4">
                  <h3 className="mb-2 text-sm font-medium text-foreground">Missing Tags</h3>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(tagCompliance.missing_tags).map(([tag, count]) => (
                      <div
                        key={tag}
                        className="rounded border border-border bg-card px-3 py-1.5 text-xs"
                      >
                        <span className="font-medium text-foreground">{tag}</span>
                        <span className="ml-1 text-muted-foreground">({count} resources)</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Non-compliant resources table */}
              {!tagCompliance && !nonCompliant?.resources.length ? (
                <p className="py-8 text-center text-sm text-muted-foreground">
                  Tag compliance not configured. Set required tags in settings.
                </p>
              ) : !nonCompliant?.resources.length ? (
                <p className="py-8 text-center text-sm text-muted-foreground">
                  All resources are tag-compliant.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border text-left text-muted-foreground">
                        <th className="px-3 py-2">Resource ARN</th>
                        <th className="px-3 py-2">Type</th>
                        <th className="px-3 py-2">Region</th>
                        <th className="px-3 py-2">Missing Tags</th>
                      </tr>
                    </thead>
                    <tbody>
                      {nonCompliant.resources.map((r) => (
                        <tr key={r.resource_arn} className="border-b border-border/50">
                          <td className="max-w-[300px] truncate px-3 py-2 font-mono text-xs text-foreground">
                            {r.resource_arn}
                          </td>
                          <td className="px-3 py-2 text-muted-foreground">{r.resource_type}</td>
                          <td className="px-3 py-2 text-muted-foreground">{r.region}</td>
                          <td className="px-3 py-2">
                            {r.missing_tags.map((tag) => (
                              <span
                                key={tag}
                                className="mr-1 inline-block rounded bg-red-500/20 px-1.5 py-0.5 text-xs text-red-400"
                              >
                                {tag}
                              </span>
                            ))}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p className="mt-2 text-xs text-muted-foreground">
                    Showing {nonCompliant.resources.length} of {nonCompliant.total} non-compliant resources
                  </p>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
