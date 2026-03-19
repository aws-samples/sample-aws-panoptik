import { cn } from "../../lib/utils";
import type { IncidentEvent } from "../../types/incident";

interface IncidentTimelineProps {
  events: IncidentEvent[];
}

const EVENT_ICONS: Record<string, { icon: string; color: string }> = {
  alarm: { icon: "!", color: "bg-red-500" },
  security: { icon: "S", color: "bg-orange-500" },
  config_change: { icon: "C", color: "bg-blue-500" },
  status_change: { icon: "->", color: "bg-green-500" },
  metric: { icon: "M", color: "bg-purple-500" },
};

export function IncidentTimeline({ events }: IncidentTimelineProps) {
  const sorted = [...events].sort(
    (a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime(),
  );

  return (
    <div className="overflow-x-auto" data-testid="incident-timeline">
      <div className="flex items-start gap-4 pb-2" style={{ minWidth: sorted.length * 160 }}>
        {sorted.map((event, idx) => {
          const config = EVENT_ICONS[event.event_type] ?? {
            icon: "?",
            color: "bg-gray-500",
          };
          return (
            <div key={event.id} className="flex flex-col items-center" style={{ minWidth: 140 }}>
              <div className="flex items-center gap-2">
                {idx > 0 && (
                  <div className="h-px w-8 bg-border" />
                )}
                <div
                  className={cn(
                    "flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold text-white",
                    config.color,
                  )}
                >
                  {config.icon}
                </div>
                {idx < sorted.length - 1 && (
                  <div className="h-px w-8 bg-border" />
                )}
              </div>
              <p className="mt-1 text-center text-[10px] text-muted-foreground">
                {new Date(event.timestamp).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </p>
              <p className="mt-0.5 max-w-[130px] text-center text-xs text-foreground">
                {event.description}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
