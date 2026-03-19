import { useResourceSecurityGroups, useResourceSecurityContext } from "../../../lib/queries/resourceDetailQueries";
import { useResourceFindings } from "../../../lib/queries/securityQueries";
import { Skeleton } from "../../ui/Skeleton";
import { cn } from "../../../lib/utils";

interface SecurityTabProps {
  resourceId: string;
}

const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: "bg-red-500",
  HIGH: "bg-orange-500",
  MEDIUM: "bg-yellow-500",
  LOW: "bg-blue-500",
  INFORMATIONAL: "bg-gray-500",
};

export function SecurityTab({ resourceId }: SecurityTabProps) {
  const { data: sgData, isLoading: sgLoading } = useResourceSecurityGroups(resourceId);
  const { data: findings, isLoading: findingsLoading } = useResourceFindings(resourceId);
  const { data: secCtx, isLoading: secCtxLoading } = useResourceSecurityContext(resourceId);

  if (sgLoading && findingsLoading) {
    return (
      <div className="space-y-2 p-4">
        <Skeleton className="h-6 w-32" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  const groups = sgData?.security_groups ?? [];

  return (
    <div className="space-y-4 p-4" data-testid="security-tab">
      {/* Security Findings Section */}
      <div>
        <h3 className="mb-2 text-sm font-medium text-foreground">Security Findings</h3>
        {findingsLoading ? (
          <Skeleton className="h-20 w-full" />
        ) : !findings?.length ? (
          <p className="text-xs text-muted-foreground">No security findings for this resource.</p>
        ) : (
          <div className="space-y-2">
            {findings.map((f) => (
              <div key={f.finding_id} className="rounded border border-border p-2">
                <div className="flex items-center gap-2">
                  <span
                    className={cn(
                      "inline-block rounded px-1.5 py-0.5 text-xs font-medium text-white",
                      SEVERITY_COLORS[f.severity] ?? "bg-gray-500",
                    )}
                  >
                    {f.severity}
                  </span>
                  <span className="text-xs font-medium text-foreground">{f.title}</span>
                  <span className="ml-auto text-xs text-muted-foreground">{f.source}</span>
                </div>
                {f.recommendation && (
                  <p className="mt-1 text-xs text-muted-foreground">{f.recommendation}</p>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Security Context Section */}
      <div>
        <h3 className="mb-2 text-sm font-medium text-foreground">Security Context</h3>
        {secCtxLoading ? (
          <Skeleton className="h-16 w-full" />
        ) : secCtx && (secCtx.encrypted_at_rest !== null || secCtx.encrypted_in_transit !== null || secCtx.public_access !== null || secCtx.iam_role !== null) ? (
          <div className="grid grid-cols-2 gap-2">
            {secCtx.encrypted_at_rest !== null && (
              <div className="rounded border border-border p-2">
                <span className="text-xs text-muted-foreground">Encrypted at rest</span>
                <div className={cn("text-sm font-medium", secCtx.encrypted_at_rest ? "text-green-400" : "text-red-400")}>
                  {secCtx.encrypted_at_rest ? "Yes" : "No"}
                </div>
              </div>
            )}
            {secCtx.encrypted_in_transit !== null && (
              <div className="rounded border border-border p-2">
                <span className="text-xs text-muted-foreground">Encrypted in transit</span>
                <div className={cn("text-sm font-medium", secCtx.encrypted_in_transit ? "text-green-400" : "text-red-400")}>
                  {secCtx.encrypted_in_transit ? "Yes" : "No"}
                </div>
              </div>
            )}
            {secCtx.public_access !== null && (
              <div className="rounded border border-border p-2">
                <span className="text-xs text-muted-foreground">Public access</span>
                <div className={cn("text-sm font-medium", secCtx.public_access ? "text-red-400" : "text-green-400")}>
                  {secCtx.public_access ? "Yes" : "No"}
                </div>
              </div>
            )}
            {secCtx.iam_role && (
              <div className="col-span-2 rounded border border-border p-2">
                <span className="text-xs text-muted-foreground">IAM Role</span>
                <div className="truncate text-sm font-mono text-foreground">{secCtx.iam_role}</div>
              </div>
            )}
          </div>
        ) : (
          <p className="text-xs text-muted-foreground">
            No security context available for this resource type.
          </p>
        )}
      </div>

      {/* Security Groups Section */}
      <div>
        <h3 className="mb-2 text-sm font-medium text-foreground">Security Groups</h3>
        {groups.length === 0 ? (
          <p className="text-xs text-muted-foreground">
            No security groups associated with this resource.
          </p>
        ) : (
          groups.map((sg) => (
            <div key={sg.group_id} className="mb-3 rounded-lg border border-border p-3">
              <div className="mb-2 flex items-center gap-2">
                <span className="text-sm font-medium text-foreground">{sg.group_name}</span>
                <span className="text-xs text-muted-foreground">{sg.group_id}</span>
                {sg.vpc_id && (
                  <span className="text-xs text-muted-foreground">VPC: {sg.vpc_id}</span>
                )}
              </div>

              {sg.rules.length > 0 ? (
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-border text-left text-muted-foreground">
                      <th className="px-2 py-1">Direction</th>
                      <th className="px-2 py-1">Protocol</th>
                      <th className="px-2 py-1">Port Range</th>
                      <th className="px-2 py-1">Source/Dest</th>
                      <th className="px-2 py-1">Description</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sg.rules.map((rule, idx) => (
                      <tr key={idx} className="border-b border-border/50 text-foreground">
                        <td className="px-2 py-1">
                          <span
                            className={
                              rule.direction === "inbound"
                                ? "text-blue-400"
                                : "text-orange-400"
                            }
                          >
                            {rule.direction}
                          </span>
                        </td>
                        <td className="px-2 py-1">{rule.protocol}</td>
                        <td className="px-2 py-1">{rule.port_range}</td>
                        <td className="px-2 py-1 font-mono">{rule.source_dest}</td>
                        <td className="px-2 py-1 text-muted-foreground">{rule.description}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="text-xs text-muted-foreground">No rules configured.</p>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
