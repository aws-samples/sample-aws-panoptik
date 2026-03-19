import { useEffect, useRef } from "react";
import cytoscape from "cytoscape";
import cytoscapeElk from "cytoscape-elk";
import { useResourceDependencies } from "../../../lib/queries/resourceDetailQueries";
import { useUiStore } from "../../../stores/uiStore";
import { graphStyles } from "../../graph/graphStyles";
import { elkLayoutOptions } from "../../graph/elkLayoutOptions";
import { Skeleton } from "../../ui/Skeleton";

// Register ELK layout extension
cytoscapeElk(cytoscape);

interface DependenciesTabProps {
  resourceId: string;
}

export function DependenciesTab({ resourceId }: DependenciesTabProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);
  const { data, isLoading } = useResourceDependencies(resourceId);
  const selectResource = useUiStore((s) => s.selectResource);
  const setViewMode = useUiStore((s) => s.setViewMode);

  useEffect(() => {
    if (!containerRef.current || !data || data.nodes.length === 0) return;

    const cy = cytoscape({
      container: containerRef.current,
      elements: [
        ...data.nodes.map((node) => ({
          data: {
            id: node.id,
            label: node.name || node.id,
            displayLabel: `${node.service || node.resource_type}\n${node.name || node.id}`,
            type: node.resource_type,
            healthStatus: node.health_status,
            service: node.service || node.resource_type,
            isRoot: node.id === data.root_id,
          },
        })),
        ...data.edges.map((edge) => ({
          data: {
            source: edge.source,
            target: edge.target,
            label: edge.relationship_type,
          },
        })),
      ],
      style: graphStyles,
      layout: elkLayoutOptions,
      userZoomingEnabled: true,
      userPanningEnabled: true,
      boxSelectionEnabled: false,
    });

    cy.on("tap", "node", (evt) => {
      const nodeId = evt.target.id();
      if (nodeId !== resourceId) {
        selectResource(nodeId);
      }
    });

    cyRef.current = cy;

    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, [data, resourceId, selectResource]);

  if (isLoading) {
    return (
      <div className="space-y-2 p-4">
        <Skeleton className="h-6 w-32" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (!data || data.nodes.length === 0) {
    return (
      <div className="p-4" data-testid="dependencies-tab">
        <p className="py-8 text-center text-sm text-muted-foreground">
          No dependency data available for this resource.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-2 p-4" data-testid="dependencies-tab">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-medium text-foreground">
          Dependencies ({data.nodes.length} nodes, {data.edges.length} edges)
        </h3>
        <button
          onClick={() => setViewMode("split")}
          className="rounded bg-muted px-2 py-1 text-xs text-foreground hover:bg-muted/80"
        >
          Expand
        </button>
      </div>
      <div
        ref={containerRef}
        className="h-[300px] w-full rounded-lg border border-border bg-background"
        data-testid="dependency-graph-mini"
      />
    </div>
  );
}
