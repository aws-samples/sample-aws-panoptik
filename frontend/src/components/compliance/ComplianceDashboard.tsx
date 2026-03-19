import type { ComplianceEvaluation } from "../../types/compliance";
import { GradeDisplay } from "./GradeDisplay";

export function ComplianceDashboard({
  evaluation,
}: {
  evaluation: ComplianceEvaluation;
}) {
  return (
    <div data-testid="compliance-dashboard">
      {/* Top row: grade + stats */}
      <div className="mb-6 flex flex-wrap items-start gap-6">
        <GradeDisplay
          grade={evaluation.grade}
          percentage={evaluation.compliance_percentage}
        />
        <div className="flex gap-4">
          <div className="rounded-lg border border-border bg-card p-4 text-center">
            <p className="text-2xl font-bold text-foreground">
              {evaluation.total_controls}
            </p>
            <p className="text-xs text-muted-foreground">Total Controls</p>
          </div>
          <div className="rounded-lg border border-border bg-card p-4 text-center">
            <p className="text-2xl font-bold text-green-500">
              {evaluation.passing}
            </p>
            <p className="text-xs text-muted-foreground">Passing</p>
          </div>
          <div className="rounded-lg border border-border bg-card p-4 text-center">
            <p className="text-2xl font-bold text-red-500">
              {evaluation.failing}
            </p>
            <p className="text-xs text-muted-foreground">Failing</p>
          </div>
        </div>
      </div>

      {/* Category breakdown */}
      {evaluation.categories.length > 0 && (
        <div className="mb-6">
          <h3 className="mb-3 text-sm font-medium text-foreground">
            Category Breakdown
          </h3>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-4">
            {evaluation.categories.map((cat) => (
              <div
                key={cat.name}
                className="rounded-lg border border-border bg-card p-3"
              >
                <p className="text-sm font-medium text-foreground">
                  {cat.name}
                </p>
                <div className="mt-1 flex items-center justify-between">
                  <span className="text-lg font-bold text-foreground">
                    {cat.score.toFixed(0)}%
                  </span>
                  <span className="text-xs text-muted-foreground">
                    {cat.passing}/{cat.passing + cat.failing}
                  </span>
                </div>
                <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-green-500"
                    style={{ width: `${cat.score}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
