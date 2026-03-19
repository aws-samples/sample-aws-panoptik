import { DRGapTable } from "../components/dr/DRGapTable";
import { DRScorecardCard } from "../components/dr/DRScorecardCard";
import { DRServiceGradeCard } from "../components/dr/DRServiceGradeCard";
import { useDRGaps, useDRScorecard } from "../lib/queries/drQueries";

export function DRPage() {
  const {
    data: scorecard,
    isLoading: scorecardLoading,
    error: scorecardError,
    refetch: refetchScorecard,
  } = useDRScorecard();
  const {
    data: gapsData,
    isLoading: gapsLoading,
    error: gapsError,
  } = useDRGaps();

  const error = scorecardError || gapsError;

  return (
    <div
      className="flex h-full flex-col overflow-auto p-6"
      data-testid="dr-page"
    >
      <h1 className="mb-6 text-2xl font-bold text-foreground">
        DR Readiness Scorecard
      </h1>

      {error && (
        <div className="mb-6 rounded-lg border border-red-500/50 bg-red-500/10 p-4">
          <p className="text-sm text-red-400">
            Failed to load DR readiness data.{" "}
            <button
              onClick={() => void refetchScorecard()}
              className="underline hover:text-red-300"
            >
              Retry
            </button>
          </p>
        </div>
      )}

      <div className="mb-6">
        <DRScorecardCard scorecard={scorecard} isLoading={scorecardLoading} />
      </div>

      <div className="mb-6">
        <h2 className="mb-3 text-lg font-semibold text-foreground">
          Service Grades
        </h2>
        {scorecardLoading ? (
          <p className="py-4 text-center text-sm text-muted-foreground">
            Loading service grades...
          </p>
        ) : (
          <DRServiceGradeCard services={scorecard?.services ?? []} />
        )}
      </div>

      <div>
        <h2 className="mb-3 text-lg font-semibold text-foreground">
          DR Gap Report
        </h2>
        {gapsLoading ? (
          <p className="py-8 text-center text-sm text-muted-foreground">
            Loading gaps...
          </p>
        ) : (
          <>
            <DRGapTable gaps={gapsData?.gaps ?? []} />
            {gapsData && gapsData.total > 0 && (
              <p className="mt-2 text-xs text-muted-foreground">
                {gapsData.total} gap{gapsData.total !== 1 ? "s" : ""} found
              </p>
            )}
          </>
        )}
      </div>
    </div>
  );
}
