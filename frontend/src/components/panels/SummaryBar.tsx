import { Skeleton } from "../ui/Skeleton";

interface SummaryBarProps {
  totalRegions: number;
  totalResources: number;
  totalAlarms: number;
  isLoading: boolean;
}

export function SummaryBar({
  totalRegions,
  totalResources,
  totalAlarms,
  isLoading,
}: SummaryBarProps) {
  if (isLoading) {
    return (
      <div className="flex h-10 items-center justify-center gap-6 border-y border-border bg-muted/50 px-4" data-testid="summary-bar">
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-4 w-24" />
      </div>
    );
  }

  return (
    <div
      className="flex h-10 items-center justify-center gap-6 border-y border-border bg-muted/50 px-4 text-sm"
      data-testid="summary-bar"
    >
      <span className="text-muted-foreground">
        <span className="font-medium text-foreground">
          {totalRegions.toLocaleString()}
        </span>{" "}
        regions
      </span>
      <span className="text-border">|</span>
      <span className="text-muted-foreground">
        <span className="font-medium text-foreground">
          {totalResources.toLocaleString()}
        </span>{" "}
        resources
      </span>
      <span className="text-border">|</span>
      <span className="text-muted-foreground">
        <span
          className={
            totalAlarms > 0
              ? "font-medium text-critical"
              : "font-medium text-foreground"
          }
        >
          {totalAlarms.toLocaleString()}
        </span>{" "}
        alarms
      </span>
    </div>
  );
}
