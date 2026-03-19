import type { ServiceDRScore } from "../../types/dr";

interface Props {
  services: ServiceDRScore[];
}

const gradeColors: Record<string, string> = {
  A: "bg-green-500/20 text-green-400 border-green-500/50",
  B: "bg-blue-500/20 text-blue-400 border-blue-500/50",
  C: "bg-yellow-500/20 text-yellow-400 border-yellow-500/50",
  D: "bg-orange-500/20 text-orange-400 border-orange-500/50",
  F: "bg-red-500/20 text-red-400 border-red-500/50",
};

export function DRServiceGradeCard({ services }: Props) {
  if (services.length === 0) {
    return (
      <div className="rounded-lg border border-border bg-card p-8 text-center">
        <p className="text-sm text-muted-foreground">
          No services assessed yet.
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
      {services.map((svc) => (
        <div
          key={svc.service_name}
          className="rounded-lg border border-border bg-card p-4"
        >
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium text-foreground">
              {svc.service_name}
            </p>
            <span
              className={`inline-block rounded-full border px-2 py-0.5 text-xs font-bold ${gradeColors[svc.grade] ?? ""}`}
            >
              {svc.grade}
            </span>
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            {svc.resource_count} resource{svc.resource_count !== 1 ? "s" : ""}
          </p>
          <div className="mt-1 flex gap-3 text-xs">
            <span className="text-green-400">
              {svc.protected_count} protected
            </span>
            {svc.unprotected_count > 0 && (
              <span className="text-red-400">
                {svc.unprotected_count} unprotected
              </span>
            )}
          </div>
          <div className="mt-2 h-1.5 w-full rounded-full bg-muted">
            <div
              className="h-1.5 rounded-full bg-green-500"
              style={{
                width: `${svc.resource_count > 0 ? (svc.protected_count / svc.resource_count) * 100 : 0}%`,
              }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
