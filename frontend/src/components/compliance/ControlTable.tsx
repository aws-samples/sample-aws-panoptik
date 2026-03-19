import { useMemo, useState } from "react";
import type { ComplianceControl } from "../../types/compliance";
import { cn } from "../../lib/utils";

const SEVERITY_ORDER: Record<string, number> = {
  CRITICAL: 0,
  HIGH: 1,
  MEDIUM: 2,
  LOW: 3,
};

const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: "bg-red-500",
  HIGH: "bg-orange-500",
  MEDIUM: "bg-yellow-500",
  LOW: "bg-blue-500",
};

type StatusFilter = "all" | "FAIL" | "PASS";
type SortField = "severity" | "affected_resource_count" | "control_id";

export function ControlTable({
  controls,
  onSelectControl,
}: {
  controls: ComplianceControl[];
  onSelectControl: (control: ComplianceControl) => void;
}) {
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [sortField, setSortField] = useState<SortField>("severity");
  const [sortAsc, setSortAsc] = useState(true);

  const filtered = useMemo(() => {
    let items = [...controls];
    if (statusFilter !== "all") {
      items = items.filter((c) => c.status === statusFilter);
    }
    items.sort((a, b) => {
      let cmp = 0;
      if (sortField === "severity") {
        cmp =
          (SEVERITY_ORDER[a.severity] ?? 9) -
          (SEVERITY_ORDER[b.severity] ?? 9);
      } else if (sortField === "affected_resource_count") {
        cmp = a.affected_resource_count - b.affected_resource_count;
      } else {
        cmp = a.control_id.localeCompare(b.control_id);
      }
      return sortAsc ? cmp : -cmp;
    });
    return items;
  }, [controls, statusFilter, sortField, sortAsc]);

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(true);
    }
  };

  return (
    <div data-testid="control-table">
      {/* Filters */}
      <div className="mb-3 flex items-center gap-3">
        <span className="text-sm text-muted-foreground">Filter:</span>
        {(["all", "FAIL", "PASS"] as StatusFilter[]).map((f) => (
          <button
            key={f}
            onClick={() => setStatusFilter(f)}
            className={cn(
              "rounded px-3 py-1 text-xs font-medium",
              statusFilter === f
                ? "bg-primary text-primary-foreground"
                : "bg-muted text-muted-foreground hover:text-foreground",
            )}
          >
            {f === "all" ? "All" : f === "FAIL" ? "Failing" : "Passing"}
          </button>
        ))}
        <span className="ml-auto text-xs text-muted-foreground">
          {filtered.length} controls
        </span>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border text-left text-muted-foreground">
              <th
                className="cursor-pointer px-3 py-2"
                onClick={() => handleSort("control_id")}
              >
                Control ID{" "}
                {sortField === "control_id" ? (sortAsc ? "^" : "v") : ""}
              </th>
              <th className="px-3 py-2">Name</th>
              <th className="px-3 py-2">Status</th>
              <th
                className="cursor-pointer px-3 py-2"
                onClick={() => handleSort("severity")}
              >
                Severity{" "}
                {sortField === "severity" ? (sortAsc ? "^" : "v") : ""}
              </th>
              <th className="px-3 py-2">Category</th>
              <th
                className="cursor-pointer px-3 py-2"
                onClick={() => handleSort("affected_resource_count")}
              >
                Affected{" "}
                {sortField === "affected_resource_count"
                  ? sortAsc
                    ? "^"
                    : "v"
                  : ""}
              </th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((control) => (
              <tr
                key={control.control_id}
                onClick={() => onSelectControl(control)}
                className="cursor-pointer border-b border-border/50 hover:bg-muted/50"
              >
                <td className="px-3 py-2 font-mono text-xs text-foreground">
                  {control.control_id}
                </td>
                <td className="max-w-[300px] truncate px-3 py-2 text-foreground">
                  {control.name}
                </td>
                <td className="px-3 py-2">
                  <span
                    className={cn(
                      "rounded px-2 py-0.5 text-xs font-medium text-white",
                      control.status === "PASS"
                        ? "bg-green-500"
                        : "bg-red-500",
                    )}
                  >
                    {control.status}
                  </span>
                </td>
                <td className="px-3 py-2">
                  <span
                    className={cn(
                      "rounded px-2 py-0.5 text-xs font-medium text-white",
                      SEVERITY_COLORS[control.severity] ?? "bg-gray-500",
                    )}
                  >
                    {control.severity}
                  </span>
                </td>
                <td className="px-3 py-2 text-muted-foreground">
                  {control.category}
                </td>
                <td className="px-3 py-2 text-muted-foreground">
                  {control.affected_resource_count}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
