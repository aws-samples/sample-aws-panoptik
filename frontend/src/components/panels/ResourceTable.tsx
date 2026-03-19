import { useMemo, useState } from "react";
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  getFilteredRowModel,
  getSortedRowModel,
  useReactTable,
  type SortingState,
  type ColumnFiltersState,
} from "@tanstack/react-table";
import type { RegionResource } from "../../types/region";
import type { HealthStatus } from "../../types/region";
import { cn } from "../../lib/utils";
import { useUiStore } from "../../stores/uiStore";
import { Skeleton } from "../ui/Skeleton";

interface ResourceTableProps {
  resources: RegionResource[];
  isLoading: boolean;
}

const statusBadgeClass: Record<HealthStatus, string> = {
  healthy: "bg-healthy/20 text-healthy",
  warning: "bg-warning/20 text-warning",
  critical: "bg-critical/20 text-critical",
  unknown: "bg-unknown/20 text-unknown",
};

const columnHelper = createColumnHelper<RegionResource>();

const columns = [
  columnHelper.accessor("resourceName", {
    header: "Name",
    cell: (info) => info.getValue(),
  }),
  columnHelper.accessor("resourceType", {
    header: "Type",
    cell: (info) => info.getValue(),
    filterFn: "equals",
  }),
  columnHelper.accessor("status", {
    header: "Status",
    cell: (info) => {
      const status = info.getValue();
      return (
        <span
          className={cn(
            "inline-block rounded-full px-2 py-0.5 text-xs font-medium",
            statusBadgeClass[status],
          )}
        >
          {status}
        </span>
      );
    },
    filterFn: "equals",
  }),
  columnHelper.accessor("availabilityZone", {
    header: "AZ",
    cell: (info) => info.getValue(),
  }),
];

export function ResourceTable({ resources, isLoading }: ResourceTableProps) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>([]);
  const selectResource = useUiStore((s) => s.selectResource);
  const selectedResource = useUiStore((s) => s.selectedResource);

  const [serviceFilter, setServiceFilter] = useState("");

  const serviceOptions = useMemo(() => {
    const services = new Set<string>();
    for (const r of resources) {
      // Extract service name: "AWS::EC2::Instance" → "EC2"
      const parts = r.resourceType.split("::");
      if (parts.length >= 2) {
        services.add(parts[1]);
      }
    }
    return [...services].sort();
  }, [resources]);

  const typeOptions = useMemo(
    () => {
      const types = [...new Set(resources.map((r) => r.resourceType))].sort();
      if (!serviceFilter) return types;
      return types.filter((t) => t.split("::")[1] === serviceFilter);
    },
    [resources, serviceFilter],
  );

  const statusOptions = useMemo(
    () => [...new Set(resources.map((r) => r.status))].sort(),
    [resources],
  );

  const filteredResources = useMemo(() => {
    if (!serviceFilter) return resources;
    return resources.filter((r) => r.resourceType.split("::")[1] === serviceFilter);
  }, [resources, serviceFilter]);

  const table = useReactTable({
    data: filteredResources,
    columns,
    state: { sorting, columnFilters },
    onSortingChange: setSorting,
    onColumnFiltersChange: setColumnFilters,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
  });

  const typeFilter =
    (table.getColumn("resourceType")?.getFilterValue() as string) ?? "";
  const statusFilter =
    (table.getColumn("status")?.getFilterValue() as string) ?? "";

  if (isLoading) {
    return (
      <div className="space-y-2 p-4">
        {Array.from({ length: 5 }).map((_, i) => (
          <Skeleton key={i} className="h-10 w-full" />
        ))}
      </div>
    );
  }

  return (
    <div>
      <div className="mb-3 flex gap-3">
        <select
          value={serviceFilter}
          onChange={(e) => {
            setServiceFilter(e.target.value);
            // Clear the type filter when service changes
            table.getColumn("resourceType")?.setFilterValue(undefined);
          }}
          className="rounded border border-border bg-muted px-2 py-1 text-sm text-foreground"
          aria-label="Filter by service"
        >
          <option value="">All Services</option>
          {serviceOptions.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <select
          value={typeFilter}
          onChange={(e) =>
            table
              .getColumn("resourceType")
              ?.setFilterValue(e.target.value || undefined)
          }
          className="rounded border border-border bg-muted px-2 py-1 text-sm text-foreground"
          aria-label="Filter by type"
        >
          <option value="">All Types</option>
          {typeOptions.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) =>
            table
              .getColumn("status")
              ?.setFilterValue(e.target.value || undefined)
          }
          className="rounded border border-border bg-muted px-2 py-1 text-sm text-foreground"
          aria-label="Filter by status"
        >
          <option value="">All Statuses</option>
          {statusOptions.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id} className="border-b border-border">
                {hg.headers.map((header) => (
                  <th
                    key={header.id}
                    className="cursor-pointer select-none px-3 py-2 text-left font-medium text-muted-foreground hover:text-foreground"
                    onClick={header.column.getToggleSortingHandler()}
                  >
                    {flexRender(
                      header.column.columnDef.header,
                      header.getContext(),
                    )}
                    {{
                      asc: " ^",
                      desc: " v",
                    }[header.column.getIsSorted() as string] ?? ""}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr
                key={row.id}
                className={cn(
                  "border-b border-border/50 transition-colors hover:bg-muted/30",
                  selectedResource === row.original.resourceId &&
                    "bg-muted/50",
                )}
                onClick={() => selectResource(row.original.resourceId)}
              >
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} className="px-3 py-2 text-foreground">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
