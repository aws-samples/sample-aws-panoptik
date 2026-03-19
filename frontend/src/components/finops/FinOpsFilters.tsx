import { cn } from "../../lib/utils";
import type { FinOpsFilters as FinOpsFiltersType } from "../../types/finops";

interface FinOpsFiltersProps {
  filters: FinOpsFiltersType;
  onFiltersChange: (filters: FinOpsFiltersType) => void;
}

const TYPE_OPTIONS = [
  { value: undefined, label: "All Types" },
  { value: "right-sizing" as const, label: "Right-Sizing" },
  { value: "idle" as const, label: "Idle Resources" },
  { value: "ri-sp" as const, label: "RI/SP Coverage" },
];

export function FinOpsFilters({ filters, onFiltersChange }: FinOpsFiltersProps) {
  return (
    <div className="flex flex-wrap items-center gap-3" data-testid="finops-filters">
      {TYPE_OPTIONS.map((opt) => (
        <button
          key={opt.label}
          onClick={() =>
            onFiltersChange({ ...filters, type: opt.value })
          }
          className={cn(
            "rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
            filters.type === opt.value
              ? "bg-primary text-primary-foreground"
              : "bg-muted text-muted-foreground hover:bg-muted/80",
          )}
        >
          {opt.label}
        </button>
      ))}

      <div className="flex items-center gap-1.5">
        <label
          htmlFor="min-savings"
          className="text-xs text-muted-foreground"
        >
          Min savings $
        </label>
        <input
          id="min-savings"
          type="number"
          min={0}
          step={10}
          value={filters.min_savings ?? ""}
          onChange={(e) =>
            onFiltersChange({
              ...filters,
              min_savings: e.target.value ? Number(e.target.value) : undefined,
            })
          }
          className="w-20 rounded border border-border bg-background px-2 py-1 text-xs text-foreground"
          placeholder="0"
        />
      </div>

      {(filters.type || filters.min_savings !== undefined) && (
        <button
          onClick={() =>
            onFiltersChange({
              sort_by: filters.sort_by,
              sort_order: filters.sort_order,
            })
          }
          className="text-xs text-muted-foreground underline hover:text-foreground"
        >
          Clear filters
        </button>
      )}
    </div>
  );
}
