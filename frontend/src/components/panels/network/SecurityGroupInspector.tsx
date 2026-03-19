import { useSecurityGroupDetail } from "../../../lib/queries/networkQueries";

interface SecurityGroupInspectorProps {
  sgId: string | undefined;
  onClose: () => void;
}

export function SecurityGroupInspector({
  sgId,
  onClose,
}: SecurityGroupInspectorProps) {
  const { data: sg, isLoading } = useSecurityGroupDetail(sgId);

  if (!sgId) return null;

  return (
    <div
      className="absolute right-0 top-0 z-20 h-full w-80 overflow-auto border-l border-border bg-background p-4 shadow-lg"
      data-testid="sg-inspector"
    >
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-foreground">
          Security Group
        </h3>
        <button
          onClick={onClose}
          className="rounded px-2 py-1 text-xs text-muted-foreground hover:bg-muted"
        >
          Close
        </button>
      </div>

      {isLoading && (
        <p className="text-xs text-muted-foreground">Loading...</p>
      )}

      {sg && (
        <>
          <div className="mb-3 space-y-1 text-xs">
            <p className="text-foreground">
              <span className="text-muted-foreground">ID:</span> {sg.group_id}
            </p>
            <p className="text-foreground">
              <span className="text-muted-foreground">Name:</span>{" "}
              {sg.group_name}
            </p>
            <p className="text-foreground">
              <span className="text-muted-foreground">Description:</span>{" "}
              {sg.description}
            </p>
          </div>

          <h4 className="mb-1 text-xs font-medium text-foreground">
            Inbound Rules ({sg.inbound_rules.length})
          </h4>
          <div className="mb-3 space-y-1">
            {sg.inbound_rules.map((rule, i) => (
              <div
                key={i}
                className="rounded bg-muted/50 px-2 py-1 text-[11px]"
              >
                <span className="font-mono text-foreground">
                  {rule.protocol === "-1" ? "All" : rule.protocol}
                </span>
                {rule.from_port >= 0 && (
                  <span className="ml-1 text-muted-foreground">
                    {rule.from_port === rule.to_port
                      ? rule.from_port
                      : `${rule.from_port}-${rule.to_port}`}
                  </span>
                )}
                <span className="ml-1 text-blue-400">
                  {rule.cidr_ranges.join(", ") ||
                    rule.security_groups.join(", ") ||
                    "any"}
                </span>
              </div>
            ))}
            {sg.inbound_rules.length === 0 && (
              <p className="text-[11px] text-muted-foreground">
                No inbound rules
              </p>
            )}
          </div>

          <h4 className="mb-1 text-xs font-medium text-foreground">
            Outbound Rules ({sg.outbound_rules.length})
          </h4>
          <div className="space-y-1">
            {sg.outbound_rules.map((rule, i) => (
              <div
                key={i}
                className="rounded bg-muted/50 px-2 py-1 text-[11px]"
              >
                <span className="font-mono text-foreground">
                  {rule.protocol === "-1" ? "All" : rule.protocol}
                </span>
                {rule.from_port >= 0 && (
                  <span className="ml-1 text-muted-foreground">
                    {rule.from_port === rule.to_port
                      ? rule.from_port
                      : `${rule.from_port}-${rule.to_port}`}
                  </span>
                )}
                <span className="ml-1 text-blue-400">
                  {rule.cidr_ranges.join(", ") ||
                    rule.security_groups.join(", ") ||
                    "any"}
                </span>
              </div>
            ))}
            {sg.outbound_rules.length === 0 && (
              <p className="text-[11px] text-muted-foreground">
                No outbound rules
              </p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
