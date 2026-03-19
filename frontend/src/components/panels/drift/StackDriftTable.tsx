import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getFilteredRowModel,
  flexRender,
  createColumnHelper,
  type SortingState,
} from "@tanstack/react-table";
import type { StackDriftSummary } from "../../../types/drift";
import { DriftBadge } from "./DriftBadge";

interface StackDriftTableProps {
  stacks: StackDriftSummary[];
}

const columnHelper = createColumnHelper<StackDriftSummary>();

const columns = [
  columnHelper.accessor("stack_name", {
    header: "Stack Name",
    cell: (info) => (
      <span className="font-medium text-foreground">{info.getValue()}</span>
    ),
  }),
  columnHelper.accessor("region", {
    header: "Region",
    cell: (info) => (
      <span className="text-muted-foreground">{info.getValue()}</span>
    ),
  }),
  columnHelper.display({
    id: "iac_type",
    header: "IaC Type",
    cell: () => (
      <span className="text-muted-foreground">CloudFormation</span>
    ),
  }),
  columnHelper.accessor("total_resources", {
    header: "Resources",
    cell: (info) => info.getValue(),
  }),
  columnHelper.accessor("drifted_resources", {
    header: "Drifted",
    cell: (info) => {
      const value = info.getValue();
      return (
        <span className={value > 0 ? "text-orange-500 font-medium" : ""}>
          {value}
        </span>
      );
    },
  }),
  columnHelper.accessor("drift_status", {
    header: "Status",
    cell: (info) => <DriftBadge status={info.getValue()} />,
  }),
  columnHelper.accessor("last_scanned", {
    header: "Last Scanned",
    cell: (info) => {
      const val = info.getValue();
      if (!val) return <span className="text-muted-foreground">Never</span>;
      return (
        <span className="text-muted-foreground">
          {new Date(val).toLocaleString()}
        </span>
      );
    },
  }),
];

export function StackDriftTable({ stacks }: StackDriftTableProps) {
  const navigate = useNavigate();
  const [sorting, setSorting] = useState<SortingState>([]);
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const filteredData =
    statusFilter === "all"
      ? stacks
      : stacks.filter((s) => s.drift_status === statusFilter);

  const table = useReactTable({
    data: filteredData,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
  });

  return (
    <div data-testid="stack-drift-table">
      <div className="mb-3 flex items-center gap-2">
        <label className="text-xs text-muted-foreground">Filter:</label>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded border border-border bg-background px-2 py-1 text-xs text-foreground"
        >
          <option value="all">All</option>
          <option value="DRIFTED">Drifted</option>
          <option value="IN_SYNC">In Sync</option>
          <option value="NOT_CHECKED">Not Checked</option>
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
                onClick={() =>
                  navigate(
                    `/drift/stacks/${encodeURIComponent(row.original.stack_id)}`,
                  )
                }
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
                  No stacks found
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
