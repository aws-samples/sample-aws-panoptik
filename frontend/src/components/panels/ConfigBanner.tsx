import type { RegionSummary } from "../../types/region";

interface ConfigBannerProps {
  regions: RegionSummary[] | undefined;
}

export function ConfigBanner({ regions }: ConfigBannerProps) {
  if (!regions || regions.length === 0) return null;

  const totalRegions = regions.length;
  const enabledRegions = regions.filter((r) => r.resourceCount > 0).length;

  if (enabledRegions >= totalRegions) return null;

  return (
    <div
      className="flex items-center gap-2 border-b border-yellow-600/30 bg-yellow-500/10 px-4 py-2 text-xs text-yellow-200"
      role="status"
      data-testid="config-banner"
    >
      <span className="font-medium">
        AWS Config enabled in {enabledRegions} of {totalRegions} regions.
      </span>
      <span className="text-yellow-200/70">
        Enable Config in all regions for full visibility.
      </span>
    </div>
  );
}
