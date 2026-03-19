import type { Grade } from "../../types/compliance";
import { cn } from "../../lib/utils";

const GRADE_COLORS: Record<Grade, string> = {
  A: "bg-green-500 text-white",
  B: "bg-lime-500 text-white",
  C: "bg-yellow-500 text-white",
  D: "bg-orange-500 text-white",
  F: "bg-red-500 text-white",
};

export function GradeDisplay({
  grade,
  percentage,
}: {
  grade: Grade;
  percentage: number;
}) {
  return (
    <div className="flex items-center gap-4">
      <div
        className={cn(
          "flex h-16 w-16 items-center justify-center rounded-xl text-3xl font-bold",
          GRADE_COLORS[grade],
        )}
        data-testid="compliance-grade"
      >
        {grade}
      </div>
      <div>
        <p className="text-2xl font-bold text-foreground" data-testid="compliance-percentage">
          {percentage.toFixed(1)}% Compliant
        </p>
        <p className="text-sm text-muted-foreground">Overall Score</p>
      </div>
    </div>
  );
}
