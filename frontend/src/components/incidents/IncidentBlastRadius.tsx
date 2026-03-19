import { useEffect, useRef, useCallback } from "react";
import cytoscape from "cytoscape";
import { graphStyles } from "../graph/graphStyles";
import type { Incident } from "../../types/incident";

interface IncidentBlastRadiusProps {
  incident: Incident;
}

export function IncidentBlastRadius({ incident }: IncidentBlastRadiusProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);

  const handleFit = useCallback(() => {
    cyRef.current?.fit(undefined, 30);
  }, []);

  useEffect(() => {
    if (!containerRef.current || incident.affected_resources.length === 0) return;

    const nodes = incident.affected_resources.map((resourceId) => ({
      data: {
        id: resourceId,
        label: resourceId.split("/").pop() ?? resourceId,
        displayLabel: resourceId.split("/").pop() ?? resourceId,
        healthStatus: "critical",
      },
    }));

    // Create edges between resources (linear chain for v1)
    const edges = incident.affected_resources.slice(1).map((resourceId, idx) => ({
      data: {
        source: incident.affected_resources[idx],
        target: resourceId,
        label: "correlated",
      },
    }));

    const cy = cytoscape({
      container: containerRef.current,
      elements: [...nodes, ...edges],
      style: [
        ...graphStyles,
        {
          selector: "node",
          style: {
            "border-color": "#dc2626",
            "border-width": 3,
            "background-color": "#ef4444",
          },
        },
      ],
      layout: {
        name: "circle",
        padding: 30,
      },
      userZoomingEnabled: true,
      userPanningEnabled: true,
    });

    cyRef.current = cy;

    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, [incident]);

  if (incident.affected_resources.length === 0) {
    return (
      <div className="flex h-full items-center justify-center" data-testid="blast-radius-empty">
        <p className="text-sm text-muted-foreground">No affected resources identified.</p>
      </div>
    );
  }

  return (
    <div className="relative h-full w-full" data-testid="incident-blast-radius">
      <div ref={containerRef} className="h-full w-full bg-background" />
      <button
        onClick={handleFit}
        className="absolute bottom-2 right-2 rounded bg-muted/80 px-2 py-1 text-xs text-foreground backdrop-blur hover:bg-muted"
        aria-label="Fit graph"
      >
        Fit
      </button>
    </div>
  );
}
