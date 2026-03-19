import { useState } from "react";
import { useResourceActivity } from "../../../lib/queries/logsQueries";
import { relativeTime } from "../../../lib/utils";
import { Skeleton } from "../../ui/Skeleton";

interface ActivityTabProps {
  resourceId: string;
}

const DAY_OPTIONS = [
  { label: "1d", value: 1 },
  { label: "3d", value: 3 },
  { label: "7d", value: 7 },
  { label: "30d", value: 30 },
];

export function ActivityTab({ resourceId }: ActivityTabProps) {
  const [days, setDays] = useState(7);
  const { data: activity, isLoading } = useResourceActivity(resourceId, days);

  if (isLoading) {
    return (
      <div className="space-y-3 p-4" data-testid="activity-tab-loading">
        <Skeleton className="h-6 w-32" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-12 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-3 p-4" data-testid="activity-tab">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-medium text-foreground">Activity</h3>
        <div className="flex gap-1" role="group" aria-label="Day range">
          {DAY_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              onClick={() => setDays(opt.value)}
              className={`rounded px-2 py-0.5 text-xs font-medium transition-colors ${
                days === opt.value
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {(!activity?.events || activity.events.length === 0) ? (
        <p className="py-8 text-center text-sm text-muted-foreground" data-testid="activity-empty">
          No recent activity found for this resource.
        </p>
      ) : (
        <div className="max-h-[30vh] divide-y divide-border/50 overflow-auto rounded border border-border">
          {activity.events.map((event, idx) => {
            const hasError = !!event.error_code;
            const isWrite = !event.read_only;

            return (
              <div
                key={`${event.event_time}-${idx}`}
                className="flex items-start gap-3 px-3 py-2 text-xs"
                data-testid="activity-event"
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span
                      className={`font-medium ${isWrite ? "text-foreground" : "text-muted-foreground"}`}
                    >
                      {event.event_name}
                    </span>
                    {hasError && (
                      <span
                        className="rounded bg-red-400/20 px-1.5 py-0.5 text-[10px] font-medium text-red-400"
                        data-testid="error-badge"
                      >
                        {event.error_code}
                      </span>
                    )}
                    {isWrite && (
                      <span className="rounded bg-blue-400/20 px-1.5 py-0.5 text-[10px] font-medium text-blue-400">
                        write
                      </span>
                    )}
                  </div>
                  <div className="mt-0.5 text-muted-foreground">
                    {event.username && <span>{event.username}</span>}
                    {event.event_source && (
                      <span className="ml-2 text-muted-foreground/70">
                        via {event.event_source}
                      </span>
                    )}
                  </div>
                </div>
                <span
                  className="shrink-0 text-muted-foreground"
                  title={new Date(event.event_time).toLocaleString()}
                >
                  {relativeTime(event.event_time)}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
