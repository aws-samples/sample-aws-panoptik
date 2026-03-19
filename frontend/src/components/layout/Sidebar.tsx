import { Link, useLocation } from "react-router-dom";
import { cn } from "../../lib/utils";
import { useUiStore } from "../../stores/uiStore";
import { useIncidents } from "../../lib/queries/incidentQueries";
import { useDriftSummary } from "../../lib/queries/driftQueries";
import { useFinOpsSummary } from "../../lib/queries/finopsQueries";
import { BookmarksSidebar } from "./BookmarksSidebar";

const navItems = [
  { path: "/", label: "Dashboard" },
  { path: "/incidents", label: "Incidents", badgeKey: "incidents" as const },
  { path: "/security", label: "Security" },
  { path: "/compliance", label: "Compliance" },
  { path: "/finops", label: "FinOps", badgeKey: "savings" as const },
  { path: "/containers", label: "Containers" },
  { path: "/network", label: "Network" },
  { path: "/capacity", label: "Capacity" },
  { path: "/dr", label: "DR Readiness" },
  { path: "/drift", label: "Drift", badgeKey: "drift" as const },
  { path: "/health", label: "Health Check" },
];

function formatSavings(amount: number): string {
  if (amount >= 1000) return `$${(amount / 1000).toFixed(1)}k`;
  return `$${Math.round(amount)}`;
}

export function Sidebar() {
  const location = useLocation();
  const { sidebarCollapsed, toggleSidebar } = useUiStore();

  const { data: incidentData } = useIncidents();
  const { data: driftSummary } = useDriftSummary();
  const { data: finopsSummary } = useFinOpsSummary();

  const activeIncidents = incidentData?.incidents.filter(
    (i) => i.status !== "RESOLVED",
  ).length ?? 0;
  const driftCount = driftSummary?.total_drifted_resources ?? 0;
  const savings = finopsSummary?.total_potential_savings ?? 0;

  const badges: Record<string, { label: string; color: string } | null> = {
    incidents: activeIncidents > 0
      ? { label: String(activeIncidents), color: "bg-red-500" }
      : null,
    drift: driftCount > 0
      ? { label: String(driftCount), color: "bg-orange-500" }
      : null,
    savings: savings > 0
      ? { label: formatSavings(savings), color: "bg-green-600" }
      : null,
  };

  return (
    <aside
      className={cn(
        "flex flex-col border-r border-border bg-sidebar transition-all duration-200",
        sidebarCollapsed ? "w-16" : "w-56",
      )}
    >
      <div className="flex items-center justify-end p-2">
        <button
          onClick={toggleSidebar}
          className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
          aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {sidebarCollapsed ? ">>" : "<<"}
        </button>
      </div>
      <nav className="flex flex-col gap-1 p-2">
        {navItems.map((item) => {
          const badge = item.badgeKey ? badges[item.badgeKey] : null;
          return (
            <Link
              key={item.path}
              to={item.path}
              className={cn(
                "flex items-center justify-between rounded px-3 py-2 text-sm transition-colors",
                location.pathname === item.path
                  ? "bg-muted text-foreground"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground",
                sidebarCollapsed && "px-2 text-center",
              )}
            >
              <span>{sidebarCollapsed ? item.label[0] : item.label}</span>
              {badge && !sidebarCollapsed && (
                <span
                  className={cn(
                    "ml-auto rounded-full px-1.5 py-0.5 text-[10px] font-medium leading-none text-white",
                    badge.color,
                  )}
                >
                  {badge.label}
                </span>
              )}
            </Link>
          );
        })}
      </nav>
      {!sidebarCollapsed && (
        <div className="mt-auto">
          <BookmarksSidebar />
        </div>
      )}
    </aside>
  );
}
