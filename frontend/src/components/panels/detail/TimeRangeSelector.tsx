import type { TimeRange } from "../../../types/metrics";
import { cn } from "../../../lib/utils";

interface TimeRangeSelectorProps {
  value: TimeRange;
  onChange: (range: TimeRange) => void;
}

const ranges: TimeRange[] = ["1h", "6h", "1d", "7d"];

export function TimeRangeSelector({ value, onChange }: TimeRangeSelectorProps) {
  return (
    <div className="flex gap-1" role="group" aria-label="Time range">
      {ranges.map((r) => (
        <button
          key={r}
          onClick={() => onChange(r)}
          className={cn(
            "rounded px-2 py-1 text-xs font-medium transition-colors",
            value === r
              ? "bg-primary text-primary-foreground"
              : "bg-muted text-muted-foreground hover:bg-muted/80",
          )}
          aria-pressed={value === r}
        >
          {r}
        </button>
      ))}
    </div>
  );
}
