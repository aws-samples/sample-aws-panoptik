import { Popup } from "react-map-gl/maplibre";
import type { TooltipData } from "../../types/map";

interface RegionTooltipProps {
  data: TooltipData;
  onClose: () => void;
}

export function RegionTooltip({ data, onClose }: RegionTooltipProps) {
  return (
    <Popup
      longitude={data.longitude}
      latitude={data.latitude}
      closeButton={false}
      closeOnClick={false}
      onClose={onClose}
      anchor="bottom"
      offset={12}
      className="region-tooltip"
    >
      <div className="rounded border border-border bg-background px-3 py-2 text-sm shadow-lg">
        <p className="font-medium text-foreground">{data.regionName}</p>
        {data.dailyCost != null ? (
          <p className="text-muted-foreground">
            ${(data.dailyCost ?? 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}/day
          </p>
        ) : data.findingCount != null ? (
          <p className="text-muted-foreground">
            {(data.findingCount ?? 0).toLocaleString()} {(data.findingCount ?? 0) === 1 ? "finding" : "findings"}
          </p>
        ) : (
          <>
            <p className="text-muted-foreground">
              {(data.resourceCount ?? 0).toLocaleString()} resources
            </p>
            {(data.alarmCount ?? 0) > 0 && (
              <p className="text-critical">
                {data.alarmCount} {data.alarmCount === 1 ? "alarm" : "alarms"}
              </p>
            )}
          </>
        )}
      </div>
    </Popup>
  );
}
