import type { ComplianceResource } from "../../types/compliance";

export function ResourceList({
  resources,
  total,
}: {
  resources: ComplianceResource[];
  total: number;
}) {
  if (resources.length === 0) {
    return (
      <p className="py-4 text-center text-sm text-muted-foreground">
        No non-compliant resources found.
      </p>
    );
  }

  return (
    <div data-testid="resource-list">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border text-left text-muted-foreground">
              <th className="px-3 py-2">Resource ID</th>
              <th className="px-3 py-2">Name</th>
              <th className="px-3 py-2">Type</th>
              <th className="px-3 py-2">Region</th>
              <th className="px-3 py-2">Account</th>
              <th className="px-3 py-2">Violation</th>
            </tr>
          </thead>
          <tbody>
            {resources.map((r) => (
              <tr
                key={r.resource_arn || r.resource_id}
                className="border-b border-border/50"
              >
                <td className="max-w-[200px] truncate px-3 py-2 font-mono text-xs text-foreground">
                  {r.resource_id}
                </td>
                <td className="px-3 py-2 text-foreground">
                  {r.resource_name || "-"}
                </td>
                <td className="px-3 py-2 text-muted-foreground">
                  {r.resource_type}
                </td>
                <td className="px-3 py-2 text-muted-foreground">{r.region}</td>
                <td className="px-3 py-2 font-mono text-xs text-muted-foreground">
                  {r.account_id}
                </td>
                <td className="max-w-[250px] truncate px-3 py-2 text-muted-foreground">
                  {r.violation}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-muted-foreground">
        Showing {resources.length} of {total} non-compliant resources
      </p>
    </div>
  );
}
