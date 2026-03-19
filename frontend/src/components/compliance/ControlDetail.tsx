import type { ComplianceControl } from "../../types/compliance";
import { useControlResources } from "../../lib/queries/complianceQueries";
import { RemediationPanel } from "./RemediationPanel";
import { ResourceList } from "./ResourceList";
import { cn } from "../../lib/utils";

export function ControlDetail({
  control,
  frameworkId,
  onClose,
}: {
  control: ComplianceControl;
  frameworkId: string;
  onClose: () => void;
}) {
  const { data: resourcesData, isLoading: resourcesLoading } =
    useControlResources(
      control.status === "FAIL" ? control.control_id : null,
      frameworkId,
    );

  return (
    <div
      className="rounded-lg border border-border bg-card p-4"
      data-testid="control-detail"
    >
      <div className="mb-4 flex items-start justify-between">
        <div>
          <h3 className="text-lg font-medium text-foreground">
            {control.control_id}: {control.name}
          </h3>
          <p className="mt-1 text-sm text-muted-foreground">
            {control.description}
          </p>
        </div>
        <button
          onClick={onClose}
          className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
        >
          X
        </button>
      </div>

      {/* Rule info */}
      <div className="mb-4 flex flex-wrap gap-2 text-xs">
        <span
          className={cn(
            "rounded px-2 py-0.5 font-medium text-white",
            control.status === "PASS" ? "bg-green-500" : "bg-red-500",
          )}
        >
          {control.status}
        </span>
        <span className="rounded bg-muted px-2 py-0.5 text-foreground">
          {control.severity}
        </span>
        <span className="rounded bg-muted px-2 py-0.5 text-foreground">
          {control.category}
        </span>
        {control.frameworks.map((fw) => (
          <span
            key={fw}
            className="rounded bg-muted px-2 py-0.5 text-foreground"
          >
            {fw}
          </span>
        ))}
        {control.is_builtin && (
          <span className="rounded bg-blue-500/20 px-2 py-0.5 text-blue-400">
            Built-in
          </span>
        )}
      </div>

      {/* Remediation */}
      {control.status === "FAIL" && (
        <div className="mb-4">
          <RemediationPanel
            remediation={control.remediation}
            iacSnippet={control.iac_snippet}
          />
        </div>
      )}

      {/* Non-compliant resources */}
      {control.status === "FAIL" && (
        <div>
          <h4 className="mb-2 text-sm font-medium text-foreground">
            Non-Compliant Resources ({control.affected_resource_count})
          </h4>
          {resourcesLoading ? (
            <p className="py-2 text-sm text-muted-foreground">
              Loading resources...
            </p>
          ) : resourcesData ? (
            <ResourceList
              resources={resourcesData.resources}
              total={resourcesData.total}
            />
          ) : null}
        </div>
      )}
    </div>
  );
}
