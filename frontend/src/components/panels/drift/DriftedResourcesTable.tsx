import { useState } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  flexRender,
  createColumnHelper,
  type SortingState,
} from "@tanstack/react-table";
import type { ResourceDrift } from "../../../types/drift";
import { DriftBadge } from "./DriftBadge";
import { SeverityBadge } from "./SeverityBadge";

interface DriftedResourcesTableProps {
  resources: ResourceDrift[];
  onSelectResource: (resource: ResourceDrift) => void;
}

const columnHelper = createColumnHelper<ResourceDrift>();

const columns = [
  columnHelper.accessor("logical_id", {
    header: "Logical ID",
    cell: (info) => (
      <span className="font-medium text-foreground">{info.getValue()}</span>
    ),
  }),
  columnHelper.accessor("resource_type", {
    header: "Type",
    cell: (info) => (
      <span className="text-muted-foreground">{info.getValue()}</span>
    ),
  }),
  columnHelper.accessor("severity", {
    header: "Severity",
    cell: (info) => <SeverityBadge severity={info.getValue()} />,
  }),
  columnHelper.accessor("drift_status", {
    header: "Status",
    cell: (info) => <DriftBadge status={info.getValue()} />,
  }),
  columnHelper.accessor("property_differences", {
    header: "Drifted Attrs",
    cell: (info) => info.getValue().length,
  }),
  columnHelper.accessor("detected_at", {
    header: "Detected",
    cell: (info) => {
      const val = info.getValue();
      if (!val) return <span className="text-muted-foreground">--</span>;
      return (
        <span className="text-muted-foreground">
          {new Date(val).toLocaleString()}
        </span>
      );
    },
  }),
];

export function DriftedResourcesTable({
  resources,
  onSelectResource,
}: DriftedResourcesTableProps) {
  const [sorting, setSorting] = useState<SortingState>([]);

  const table = useReactTable({
    data: resources,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  return (
    <div className="overflow-x-auto" data-testid="drifted-resources-table">
      <table className="w-full text-sm">
        <thead>
          {table.getHeaderGroups().map((hg) => (
            <tr key={hg.id} className="border-b border-border">
              {hg.headers.map((header) => (
                <th
                  key={header.id}
                  className="px-3 py-2 text-left text-xs font-medium text-muted-foreground cursor-pointer select-none"
                  onClick={header.column.getToggleSortingHandler()}
                >
                  {flexRender(
                    header.column.columnDef.header,
                    header.getContext(),
                  )}
                  {{ asc: " ^", desc: " v" }[
                    header.column.getIsSorted() as string
                  ] ?? ""}
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => (
            <tr
              key={row.id}
              onClick={() => onSelectResource(row.original)}
              className="cursor-pointer border-b border-border/50 hover:bg-muted/50 transition-colors"
            >
              {row.getVisibleCells().map((cell) => (
                <td key={cell.id} className="px-3 py-2">
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </td>
              ))}
            </tr>
          ))}
          {table.getRowModel().rows.length === 0 && (
            <tr>
              <td
                colSpan={columns.length}
                className="px-3 py-8 text-center text-muted-foreground"
              >
                No drifted resources found
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
