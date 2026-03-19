import { NavigationControl } from "react-map-gl/maplibre";
import { useUiStore } from "../../stores/uiStore";
import { cn } from "../../lib/utils";

interface MapControlsProps {
  onResetView: () => void;
}

export function MapControls({ onResetView }: MapControlsProps) {
  const costOverlayEnabled = useUiStore((s) => s.costOverlayEnabled);
  const toggleCostOverlay = useUiStore((s) => s.toggleCostOverlay);
  const securityOverlayEnabled = useUiStore((s) => s.securityOverlayEnabled);
  const toggleSecurityOverlay = useUiStore((s) => s.toggleSecurityOverlay);

  return (
    <>
      <NavigationControl position="bottom-right" showCompass={false} />
      <div className="absolute bottom-24 right-2.5 z-10 flex flex-col gap-1">
        <button
          onClick={onResetView}
          className="rounded bg-background/80 px-2 py-1 text-xs text-foreground shadow backdrop-blur hover:bg-muted"
          aria-label="Reset map view"
          title="Reset view"
        >
          Reset
        </button>
        <button
          onClick={toggleCostOverlay}
          className={cn(
            "rounded px-2 py-1 text-xs shadow backdrop-blur",
            costOverlayEnabled
              ? "bg-primary text-primary-foreground"
              : "bg-background/80 text-foreground hover:bg-muted",
          )}
          aria-label="Toggle cost overlay"
          aria-pressed={costOverlayEnabled}
          title="Cost overlay"
        >
          $
        </button>
        <button
          onClick={toggleSecurityOverlay}
          className={cn(
            "rounded px-2 py-1 text-xs shadow backdrop-blur",
            securityOverlayEnabled
              ? "bg-red-600 text-white"
              : "bg-background/80 text-foreground hover:bg-muted",
          )}
          aria-label="Toggle security overlay"
          aria-pressed={securityOverlayEnabled}
          title="Security overlay"
        >
          !
        </button>
      </div>
    </>
  );
}
