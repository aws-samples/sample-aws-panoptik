import { useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useStackResources } from "../lib/queries/driftQueries";
import { DriftedResourcesTable } from "../components/panels/drift/DriftedResourcesTable";
import { DriftDiffViewer } from "../components/panels/drift/DriftDiffViewer";
import type { ResourceDrift } from "../types/drift";

export function DriftStackDetailPage() {
  const { stackId } = useParams<{ stackId: string }>();
  const navigate = useNavigate();
  const decodedStackId = stackId ? decodeURIComponent(stackId) : null;
  const { data: resources, isLoading, error } = useStackResources(decodedStackId);
  const [selectedResource, setSelectedResource] = useState<ResourceDrift | null>(null);

  return (
    <div className="h-full overflow-auto p-6" data-testid="drift-stack-detail-page">
      <div className="mb-4 flex items-center gap-3">
        <button
          onClick={() => navigate("/drift")}
          className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
          aria-label="Back to drift dashboard"
        >
          &larr;
        </button>
        <h1 className="text-xl font-bold text-foreground">
          Stack Resources
        </h1>
        {decodedStackId && (
          <span className="text-sm text-muted-foreground">
            {decodedStackId.split("/")[1] ?? decodedStackId}
          </span>
        )}
      </div>

      {isLoading && (
        <div className="space-y-2">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-12 animate-pulse rounded bg-muted" />
          ))}
        </div>
      )}

      {error && !isLoading && (
        <div className="flex flex-col items-center justify-center py-20">
          <p className="text-lg font-medium text-red-500">
            Failed to load resources
          </p>
          <p className="mt-1 text-sm text-muted-foreground">
            {error instanceof Error ? error.message : "Unknown error"}
          </p>
        </div>
      )}

      {!isLoading && !error && resources && (
        <>
          {selectedResource && (
            <div className="mb-6">
              <DriftDiffViewer
                resource={selectedResource}
                onClose={() => setSelectedResource(null)}
              />
            </div>
          )}

          <div className="rounded-lg border border-border bg-card p-4">
            <h3 className="mb-3 text-sm font-medium text-foreground">
              Resources ({resources.length})
            </h3>
            <DriftedResourcesTable
              resources={resources}
              onSelectResource={setSelectedResource}
            />
          </div>
        </>
      )}
    </div>
  );
}
