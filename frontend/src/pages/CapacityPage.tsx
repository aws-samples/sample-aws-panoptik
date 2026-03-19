import { useState } from "react";
import { CapacityAlertsTable } from "../components/capacity/CapacityAlertsTable";
import { CapacitySummaryCard } from "../components/capacity/CapacitySummaryCard";
import { ForecastChart } from "../components/capacity/ForecastChart";
import {
  useCapacityAlerts,
  useCapacityForecast,
  useCapacitySummary,
} from "../lib/queries/capacityQueries";
import type { CapacityAlert } from "../types/capacity";

export function CapacityPage() {
  const [selectedAlert, setSelectedAlert] = useState<CapacityAlert | null>(
    null,
  );

  const {
    data: summary,
    isLoading: summaryLoading,
    error: summaryError,
  } = useCapacitySummary();
  const {
    data: alertsData,
    isLoading: alertsLoading,
    error: alertsError,
    refetch: refetchAlerts,
  } = useCapacityAlerts();

  const {
    data: forecast,
    isLoading: forecastLoading,
  } = useCapacityForecast(
    selectedAlert?.resource_id ?? "",
    selectedAlert?.metric_name ?? "CPUUtilization",
    "90d",
  );

  const error = summaryError || alertsError;

  return (
    <div className="flex h-full flex-col overflow-auto p-6" data-testid="capacity-page">
      <h1 className="mb-6 text-2xl font-bold text-foreground">
        Capacity Planner
      </h1>

      {error && (
        <div className="mb-6 rounded-lg border border-red-500/50 bg-red-500/10 p-4">
          <p className="text-sm text-red-400">
            Failed to load capacity data.{" "}
            <button
              onClick={() => void refetchAlerts()}
              className="underline hover:text-red-300"
            >
              Retry
            </button>
          </p>
        </div>
      )}

      <div className="mb-6">
        <CapacitySummaryCard summary={summary} isLoading={summaryLoading} />
      </div>

      {selectedAlert && (
        <div className="mb-6">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-foreground">
              Forecast: {selectedAlert.resource_id} - {selectedAlert.metric_name}
            </h2>
            <button
              onClick={() => setSelectedAlert(null)}
              className="text-sm text-muted-foreground hover:text-foreground"
            >
              Close
            </button>
          </div>
          <ForecastChart forecast={forecast} isLoading={forecastLoading} />
          {selectedAlert.recommended_action && (
            <p className="mt-2 text-sm text-muted-foreground">
              Recommended: {selectedAlert.recommended_action}
            </p>
          )}
        </div>
      )}

      <div>
        <h2 className="mb-3 text-lg font-semibold text-foreground">
          Capacity Alerts
        </h2>
        {alertsLoading ? (
          <p className="py-8 text-center text-sm text-muted-foreground">
            Loading alerts...
          </p>
        ) : (
          <>
            <CapacityAlertsTable
              alerts={alertsData?.alerts ?? []}
              onSelect={setSelectedAlert}
              summary={summary}
            />
            {alertsData && alertsData.total > 0 && (
              <p className="mt-2 text-xs text-muted-foreground">
                {alertsData.total} alert{alertsData.total !== 1 ? "s" : ""}{" "}
                detected
              </p>
            )}
          </>
        )}
      </div>
    </div>
  );
}
