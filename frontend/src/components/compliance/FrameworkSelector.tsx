import type { ComplianceFramework } from "../../types/compliance";
import { cn } from "../../lib/utils";

export function FrameworkSelector({
  frameworks,
  selectedId,
  onSelect,
}: {
  frameworks: ComplianceFramework[];
  selectedId: string;
  onSelect: (id: string) => void;
}) {
  return (
    <div className="flex items-center gap-2" data-testid="framework-selector">
      <label className="text-sm font-medium text-muted-foreground">
        Framework:
      </label>
      <select
        value={selectedId}
        onChange={(e) => onSelect(e.target.value)}
        className="rounded border border-border bg-card px-3 py-1.5 text-sm text-foreground"
      >
        {frameworks.map((fw) => (
          <option key={fw.id} value={fw.id} disabled={fw.coming_soon}>
            {fw.name}
            {fw.coming_soon ? " (Coming Soon)" : ""}
          </option>
        ))}
      </select>
      {frameworks
        .filter((fw) => fw.coming_soon)
        .map((fw) => (
          <span
            key={fw.id}
            className={cn(
              "hidden",
              selectedId === fw.id && "inline-block",
            )}
          >
            <span className="rounded bg-yellow-500/20 px-2 py-0.5 text-xs text-yellow-500">
              Coming Soon
            </span>
          </span>
        ))}
    </div>
  );
}
