import { useMemo, useState } from "react";
import type { DRGap, DRGrade } from "../../types/dr";

interface Props {
  gaps: DRGap[];
}

const gradeStyles: Record<string, string> = {
  A: "bg-green-500/20 text-green-400 border-green-500/50",
  B: "bg-blue-500/20 text-blue-400 border-blue-500/50",
  C: "bg-yellow-500/20 text-yellow-400 border-yellow-500/50",
  D: "bg-orange-500/20 text-orange-400 border-orange-500/50",
  F: "bg-red-500/20 text-red-400 border-red-500/50",
};

const GRADES: DRGrade[] = ["A", "B", "C", "D", "F"];

const selectClass =
  "rounded border border-border bg-background px-2 py-1 text-xs text-foreground";

export function DRGapTable({ gaps }: Props) {
  const [gradeFilter, setGradeFilter] = useState<string>("");
  const [typeFilter, setTypeFilter] = useState<string>("");
  const [regionFilter, setRegionFilter] = useState<string>("");

  const types = useMemo(
    () => [...new Set(gaps.map((g) => g.resource_type.split("::").slice(-1)[0]))].sort(),
    [gaps],
  );
  const regions = useMemo(
    () => [...new Set(gaps.map((g) => g.region))].sort(),
    [gaps],
  );

  const filtered = useMemo(() => {
    return gaps.filter((g) => {
      if (gradeFilter && g.grade !== gradeFilter) return false;
      if (typeFilter && !g.resource_type.endsWith(typeFilter)) return false;
      if (regionFilter && g.region !== regionFilter) return false;
      return true;
    });
  }, [gaps, gradeFilter, typeFilter, regionFilter]);

  if (gaps.length === 0) {
    return (
      <div className="rounded-lg border border-border bg-card p-8 text-center">
        <p className="text-sm text-muted-foreground">
          No DR gaps found. All assessed resources meet DR criteria.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-lg border border-border">
      <div className="flex flex-wrap items-center gap-2 border-b border-border bg-muted/30 px-4 py-2">
        <span className="text-xs font-medium text-muted-foreground">Filters:</span>
        <select
          value={gradeFilter}
          onChange={(e) => setGradeFilter(e.target.value)}
          className={selectClass}
          aria-label="Filter by grade"
        >
          <option value="">All Grades</option>
          {GRADES.map((g) => (
            <option key={g} value={g}>{g}</option>
          ))}
        </select>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className={selectClass}
          aria-label="Filter by type"
        >
          <option value="">All Types</option>
          {types.map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
        <select
          value={regionFilter}
          onChange={(e) => setRegionFilter(e.target.value)}
          className={selectClass}
          aria-label="Filter by region"
        >
          <option value="">All Regions</option>
          {regions.map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
        <span className="ml-auto text-xs text-muted-foreground">
          {filtered.length} of {gaps.length} gaps
        </span>
      </div>
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border bg-muted/50">
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Grade
            </th>
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Resource
            </th>
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Type
            </th>
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Region
            </th>
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Gap
            </th>
            <th className="px-4 py-3 text-left font-medium text-muted-foreground">
              Recommendation
            </th>
          </tr>
        </thead>
        <tbody>
          {filtered.map((gap, i) => (
            <tr
              key={`${gap.resource_id}-${gap.gap_type}-${i}`}
              className="border-b border-border hover:bg-muted/30"
            >
              <td className="px-4 py-3">
                <span
                  className={`inline-block rounded-full border px-2 py-0.5 text-xs font-bold ${gradeStyles[gap.grade] ?? ""}`}
                >
                  {gap.grade}
                </span>
              </td>
              <td className="px-4 py-3 font-mono text-xs text-foreground">
                {gap.resource_id}
              </td>
              <td className="px-4 py-3 text-muted-foreground">
                {gap.resource_type.split("::").slice(-1)[0]}
              </td>
              <td className="px-4 py-3 text-muted-foreground">{gap.region}</td>
              <td className="px-4 py-3 text-foreground">{gap.gap_type}</td>
              <td className="px-4 py-3 text-muted-foreground">
                {gap.recommendation}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
