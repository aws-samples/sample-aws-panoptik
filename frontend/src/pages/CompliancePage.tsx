import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  useFrameworks,
  useEvaluation,
} from "../lib/queries/complianceQueries";
import { ComplianceDashboard } from "../components/compliance/ComplianceDashboard";
import { ControlTable } from "../components/compliance/ControlTable";
import { ControlDetail } from "../components/compliance/ControlDetail";
import { FrameworkSelector } from "../components/compliance/FrameworkSelector";
import { RadarChart } from "../components/compliance/RadarChart";
import { TrendChart } from "../components/compliance/TrendChart";
import { ReportExport } from "../components/compliance/ReportExport";
import type { ComplianceControl } from "../types/compliance";

export function CompliancePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const frameworkId = searchParams.get("framework") || "cis";
  const [selectedControl, setSelectedControl] =
    useState<ComplianceControl | null>(null);

  const { data: frameworksData, isLoading: frameworksLoading } =
    useFrameworks();

  const selectedFramework = frameworksData?.frameworks.find(
    (fw) => fw.id === frameworkId,
  );
  const isComingSoon = selectedFramework?.coming_soon ?? false;

  const {
    data: evaluation,
    isLoading: evalLoading,
    error: evalError,
    refetch: refetchEval,
  } = useEvaluation(frameworkId, !isComingSoon);

  const handleFrameworkSelect = (id: string) => {
    setSearchParams({ framework: id });
    setSelectedControl(null);
  };

  return (
    <div className="h-full overflow-auto p-6" data-testid="compliance-page">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-foreground">
          Compliance Dashboard
        </h1>
        {!isComingSoon && evaluation && (
          <ReportExport frameworkId={frameworkId} />
        )}
      </div>

      {/* Framework selector */}
      {frameworksLoading ? (
        <div className="mb-6 h-8 w-64 animate-pulse rounded bg-muted" />
      ) : frameworksData ? (
        <div className="mb-6">
          <FrameworkSelector
            frameworks={frameworksData.frameworks}
            selectedId={frameworkId}
            onSelect={handleFrameworkSelect}
          />
        </div>
      ) : null}

      {/* Coming Soon placeholder */}
      {isComingSoon && (
        <div
          className="flex flex-col items-center justify-center py-20"
          data-testid="coming-soon-placeholder"
        >
          <p className="text-lg font-medium text-muted-foreground">
            {selectedFramework?.name ?? frameworkId}
          </p>
          <p className="mt-2 text-sm text-muted-foreground">
            This framework is coming soon. Check back later for compliance
            evaluation.
          </p>
        </div>
      )}

      {/* Loading state */}
      {!isComingSoon && evalLoading && (
        <div className="space-y-4">
          <div className="h-24 w-full animate-pulse rounded-lg bg-muted" />
          <div className="h-64 w-full animate-pulse rounded-lg bg-muted" />
          <div className="h-48 w-full animate-pulse rounded-lg bg-muted" />
        </div>
      )}

      {/* Error state */}
      {!isComingSoon && evalError && !evalLoading && (
        <div
          className="flex flex-col items-center justify-center py-20"
          data-testid="compliance-error"
        >
          <p className="text-lg font-medium text-red-500">
            Failed to load compliance data
          </p>
          <p className="mt-1 text-sm text-muted-foreground">
            {evalError instanceof Error
              ? evalError.message
              : "An unexpected error occurred"}
          </p>
          <button
            onClick={() => refetchEval()}
            className="mt-4 rounded bg-primary px-4 py-2 text-sm text-primary-foreground hover:bg-primary/90"
          >
            Retry
          </button>
        </div>
      )}

      {/* Empty state */}
      {!isComingSoon &&
        !evalLoading &&
        !evalError &&
        evaluation &&
        evaluation.total_controls === 0 && (
          <div
            className="flex flex-col items-center justify-center py-20"
            data-testid="compliance-empty"
          >
            <p className="text-lg font-medium text-muted-foreground">
              No compliance data available
            </p>
            <p className="mt-1 text-sm text-muted-foreground">
              Run a compliance evaluation to see results here.
            </p>
          </div>
        )}

      {/* Main dashboard content */}
      {!isComingSoon && !evalLoading && !evalError && evaluation && evaluation.total_controls > 0 && (
        <>
          <ComplianceDashboard evaluation={evaluation} />

          {/* Charts row */}
          <div className="mb-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-lg border border-border bg-card p-4">
              <h3 className="mb-2 text-sm font-medium text-foreground">
                Category Scores
              </h3>
              <RadarChart categories={evaluation.categories} />
            </div>
            <div className="rounded-lg border border-border bg-card p-4">
              <h3 className="mb-2 text-sm font-medium text-foreground">
                Compliance Trend
              </h3>
              <TrendChart trend={evaluation.trend} />
            </div>
          </div>

          {/* Control detail panel */}
          {selectedControl && (
            <div className="mb-6">
              <ControlDetail
                control={selectedControl}
                frameworkId={frameworkId}
                onClose={() => setSelectedControl(null)}
              />
            </div>
          )}

          {/* Controls table */}
          <div className="rounded-lg border border-border bg-card p-4">
            <h3 className="mb-3 text-sm font-medium text-foreground">
              Controls
            </h3>
            <ControlTable
              controls={evaluation.controls}
              onSelectControl={setSelectedControl}
            />
          </div>
        </>
      )}
    </div>
  );
}
