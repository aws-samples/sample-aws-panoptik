import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type SortingState,
} from "@tanstack/react-table";
import { useState } from "react";
import { cn } from "../../lib/utils";
import type { Recommendation } from "../../types/finops";

interface RecommendationsTableProps {
  recommendations: Recommendation[];
  onSelect: (rec: Recommendation) => void;
  onDismiss: (rec: Recommendation) => void;
  isDismissing: boolean;
}

const TYPE_BADGES: Record<string, { label: string; className: string }> = {
  "right-sizing": {
    label: "Right-Sizing",
    className: "bg-blue-500/20 text-blue-400",
  },
  idle: { label: "Idle", className: "bg-yellow-500/20 text-yellow-400" },
  "ri-sp": { label: "RI/SP", className: "bg-green-500/20 text-green-400" },
};

const RISK_COLORS: Record<string, string> = {
  low: "text-green-400",
  medium: "text-yellow-400",
  high: "text-red-400",
};

function formatUSD(amount: number): string {
  return `$${amount.toFixed(2)}`;
}

const columnHelper = createColumnHelper<Recommendation>();

const columns = [
  columnHelper.accessor("type", {
    header: "Type",
    cell: (info) => {
      const badge = TYPE_BADGES[info.getValue()] ?? {
        label: info.getValue(),
        className: "bg-gray-500/20 text-gray-400",
      };
      return (
        <span
          className={cn(
            "inline-block rounded px-2 py-0.5 text-xs font-medium",
            badge.className,
          )}
        >
          {badge.label}
        </span>
      );
    },
  }),
  columnHelper.accessor("resource_id", {
    header: "Resource",
    cell: (info) => (
      <span className="font-mono text-xs">{info.getValue()}</span>
    ),
  }),
  columnHelper.accessor("current_cost", {
    header: "Current Cost",
    cell: (info) => formatUSD(info.getValue()),
  }),
  columnHelper.accessor("recommended_action", {
    header: "Action",
    cell: (info) => (
      <span className="max-w-[250px] truncate text-xs">
        {info.getValue()}
      </span>
    ),
  }),
  columnHelper.accessor("estimated_savings", {
    header: "Est. Savings",
    cell: (info) => (
      <span className="font-medium text-green-400">
        {formatUSD(info.getValue())}
      </span>
    ),
  }),
  columnHelper.accessor("risk_level", {
    header: "Risk",
    cell: (info) => (
      <span
        className={cn(
          "text-xs font-medium capitalize",
          RISK_COLORS[info.getValue()] ?? "",
        )}
      >
        {info.getValue()}
      </span>
    ),
  }),
];

export function RecommendationsTable({
  recommendations,
  onSelect,
  onDismiss,
  isDismissing,
}: RecommendationsTableProps) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: "estimated_savings", desc: true },
  ]);

  const table = useReactTable({
    data: recommendations,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  if (recommendations.length === 0) {
    return (
      <div
        className="py-12 text-center text-sm text-muted-foreground"
        data-testid="empty-state"
      >
        No recommendations found. Your infrastructure is optimized.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto" data-testid="recommendations-table">
      <table className="w-full text-sm">
        <thead>
          {table.getHeaderGroups().map((headerGroup) => (
            <tr
              key={headerGroup.id}
              className="border-b border-border text-left text-muted-foreground"
            >
              {headerGroup.headers.map((header) => (
                <th
                  key={header.id}
                  className={cn(
                    "px-3 py-2",
                    header.column.getCanSort() && "cursor-pointer select-none",
                  )}
                  onClick={header.column.getToggleSortingHandler()}
                >
                  <div className="flex items-center gap-1">
                    {flexRender(
                      header.column.columnDef.header,
                      header.getContext(),
                    )}
                    {{
                      asc: " ^",
                      desc: " v",
                    }[header.column.getIsSorted() as string] ?? null}
                  </div>
                </th>
              ))}
              <th className="px-3 py-2">Action</th>
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => (
            <tr
              key={row.id}
              className="cursor-pointer border-b border-border/50 transition-colors hover:bg-muted/50"
              onClick={() => onSelect(row.original)}
            >
              {row.getVisibleCells().map((cell) => (
                <td key={cell.id} className="px-3 py-2 text-foreground">
                  {flexRender(cell.column.columnDef.cell, cell.getContext())}
                </td>
              ))}
              <td className="px-3 py-2">
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDismiss(row.original);
                  }}
                  disabled={isDismissing}
                  className="rounded px-2 py-1 text-xs text-muted-foreground transition-colors hover:bg-muted hover:text-foreground disabled:opacity-50"
                >
                  Dismiss
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
