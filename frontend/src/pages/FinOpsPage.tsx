import { useState } from "react";
import { FinOpsFilters } from "../components/finops/FinOpsFilters";
import { RecommendationDetail } from "../components/finops/RecommendationDetail";
import { RecommendationsTable } from "../components/finops/RecommendationsTable";
import { SavingsBreakdownChart } from "../components/finops/SavingsBreakdownChart";
import { SavingsSummaryCard } from "../components/finops/SavingsSummaryCard";
import {
  useDismissRecommendation,
  useFinOpsRecommendations,
  useFinOpsSummary,
} from "../lib/queries/finopsQueries";
import type {
  FinOpsFilters as FinOpsFiltersType,
  Recommendation,
} from "../types/finops";

export function FinOpsPage() {
  const [filters, setFilters] = useState<FinOpsFiltersType>({
    sort_by: "savings",
    sort_order: "desc",
  });
  const [selectedRec, setSelectedRec] = useState<Recommendation | null>(null);

  const {
    data: summary,
    isLoading: summaryLoading,
    error: summaryError,
  } = useFinOpsSummary();
  const {
    data: recsData,
    isLoading: recsLoading,
    error: recsError,
    refetch: refetchRecs,
  } = useFinOpsRecommendations(filters);
  const dismissMutation = useDismissRecommendation();

  const handleDismiss = (rec: Recommendation) => {
    dismissMutation.mutate(
      { recommendationId: rec.id, accountId: rec.account_id },
      {
        onSuccess: () => {
          if (selectedRec?.id === rec.id) setSelectedRec(null);
        },
      },
    );
  };

  const error = summaryError || recsError;

  return (
    <div className="flex h-full" data-testid="finops-page">
      <div className="flex-1 overflow-auto p-6">
        <h1 className="mb-6 text-2xl font-bold text-foreground">
          FinOps Autopilot
        </h1>

        {error && (
          <div className="mb-6 rounded-lg border border-red-500/50 bg-red-500/10 p-4">
            <p className="text-sm text-red-400">
              Failed to load FinOps data.{" "}
              <button
                onClick={() => void refetchRecs()}
                className="underline hover:text-red-300"
              >
                Retry
              </button>
            </p>
          </div>
        )}

        <div className="mb-6">
          <SavingsSummaryCard summary={summary} isLoading={summaryLoading} />
        </div>

        <div className="mb-6">
          <SavingsBreakdownChart summary={summary} isLoading={summaryLoading} />
        </div>

        <div className="mb-4">
          <FinOpsFilters filters={filters} onFiltersChange={setFilters} />
        </div>

        {recsLoading ? (
          <p className="py-8 text-center text-sm text-muted-foreground">
            Loading recommendations...
          </p>
        ) : (
          <>
            <RecommendationsTable
              recommendations={recsData?.recommendations ?? []}
              onSelect={setSelectedRec}
              onDismiss={handleDismiss}
              isDismissing={dismissMutation.isPending}
            />
            {recsData && recsData.total > 0 && (
              <p className="mt-2 text-xs text-muted-foreground">
                Showing {recsData.filtered_total} of {recsData.total}{" "}
                recommendations
              </p>
            )}
          </>
        )}
      </div>

      {selectedRec && (
        <div className="w-96 shrink-0">
          <RecommendationDetail
            recommendation={selectedRec}
            onDismiss={handleDismiss}
            onClose={() => setSelectedRec(null)}
            isDismissing={dismissMutation.isPending}
          />
        </div>
      )}
    </div>
  );
}
