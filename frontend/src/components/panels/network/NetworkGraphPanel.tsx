import { useEffect, useRef, useCallback, useState } from "react";
import cytoscape from "cytoscape";
import cytoscapeElk from "cytoscape-elk";
import type { NetworkTopologyGraph } from "../../../types/network";
import { GraphExportButton } from "../../graph/GraphExportButton";
import { SecurityGroupInspector } from "./SecurityGroupInspector";

// Register ELK layout extension
cytoscapeElk(cytoscape);

const RESOURCE_COLORS: Record<string, string> = {
  VPC: "#3b82f6",
  Subnet: "#8b5cf6",
  InternetGateway: "#f59e0b",
  NatGateway: "#10b981",
  RouteTable: "#6b7280",
  SecurityGroup: "#ef4444",
};

const networkGraphStyles: cytoscape.StylesheetStyle[] = [
  {
    selector: "node",
    style: {
      label: "data(truncatedLabel)",
      "background-color": "#6b7280",
      color: "#e5e7eb",
      "text-valign": "bottom",
      "text-halign": "center",
      "font-size": "9px",
      "text-margin-y": 10,
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      "min-width": 60 as any,
      width: 28,
      height: 28,
      "border-width": 2,
      "border-color": "#374151",
    },
  },
  {
    selector: ":parent",
    style: {
      "background-color": "#1e293b",
      "background-opacity": 0.3,
      "border-width": 2,
      "border-color": "#475569",
      "border-style": "dashed",
      "text-valign": "top",
      "text-halign": "center",
      "font-size": "11px",
      "font-weight": "bold",
      color: "#94a3b8",
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      padding: 40 as any,
      shape: "round-rectangle",
    },
  },
  {
    selector: "node[resource_type='VPC']",
    style: { "background-color": "#3b82f6", "border-color": "#3b82f6", shape: "round-rectangle", width: 40, height: 40 },
  },
  {
    selector: "node[resource_type='Subnet']",
    style: { "background-color": "#8b5cf6", "border-color": "#8b5cf6", shape: "round-rectangle", width: 32, height: 32 },
  },
  {
    selector: "node[resource_type='InternetGateway']",
    style: { "background-color": "#f59e0b" },
  },
  {
    selector: "node[resource_type='NatGateway']",
    style: { "background-color": "#10b981" },
  },
  {
    selector: "node[resource_type='RouteTable']",
    style: { "background-color": "#6b7280" },
  },
  {
    selector: "node[resource_type='SecurityGroup']",
    style: { "background-color": "#ef4444" },
  },
  {
    selector: "edge",
    style: {
      label: "data(label)",
      "curve-style": "bezier",
      "target-arrow-shape": "triangle",
      "arrow-scale": 0.7,
      "line-color": "#4b5563",
      "target-arrow-color": "#4b5563",
      "font-size": "7px",
      color: "#9ca3af",
      "text-rotation": "autorotate",
      "text-margin-y": -8,
      width: 1.5,
    },
  },
  {
    selector: "edge[style='dashed']",
    style: { "line-style": "dashed" },
  },
];

interface NetworkGraphPanelProps {
  graph: NetworkTopologyGraph;
}

export function NetworkGraphPanel({ graph }: NetworkGraphPanelProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);
  const [selectedSg, setSelectedSg] = useState<string | undefined>();

  const getCy = useCallback(() => cyRef.current, []);

  const handleFit = useCallback(() => {
    cyRef.current?.fit(undefined, 30);
  }, []);

  const handleZoomIn = useCallback(() => {
    const cy = cyRef.current;
    if (cy) cy.zoom({ level: cy.zoom() * 1.3, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } });
  }, []);

  const handleZoomOut = useCallback(() => {
    const cy = cyRef.current;
    if (cy) cy.zoom({ level: cy.zoom() / 1.3, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } });
  }, []);

  useEffect(() => {
    if (!containerRef.current || graph.nodes.length === 0) return;

    const elements: cytoscape.ElementDefinition[] = [
      ...graph.nodes.map((node) => {
        const label = node.label || node.id;
        const truncatedLabel = label.length > 20 ? label.slice(0, 17) + "..." : label;
        return {
          data: {
            id: node.id,
            label,
            truncatedLabel,
            resource_type: node.resource_type,
            parent: node.parent || undefined,
          },
        };
      }),
      ...graph.edges.map((edge) => ({
        data: {
          source: edge.source,
          target: edge.target,
          label: edge.label,
          style: edge.style,
        },
      })),
    ];

    // Filter out edges with targets not in the node set
    const nodeIds = new Set(graph.nodes.map((n) => n.id));
    const validElements = elements.filter((el) => {
      if (el.data.source && el.data.target) {
        return nodeIds.has(el.data.source) && nodeIds.has(el.data.target);
      }
      return true;
    });

    const cy = cytoscape({
      container: containerRef.current,
      elements: validElements,
      style: networkGraphStyles,
      layout: {
        name: "elk",
        elk: {
          algorithm: "layered",
          "elk.direction": "RIGHT",
          "elk.spacing.nodeNode": "150",
          "elk.layered.spacing.edgeNodeBetweenLayers": "80",
          "elk.layered.spacing.nodeNodeBetweenLayers": "200",
          "elk.hierarchyHandling": "INCLUDE_CHILDREN",
          "elk.padding": "[top=40,left=30,bottom=30,right=30]",
        },
        fit: true,
        padding: 50,
      } as cytoscape.LayoutOptions,
      userZoomingEnabled: true,
      userPanningEnabled: true,
    });

    cy.on("tap", "node", (evt) => {
      const nodeData = evt.target.data();
      if (nodeData.resource_type === "SecurityGroup") {
        setSelectedSg(nodeData.id as string);
      }
    });

    cyRef.current = cy;

    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, [graph]);

  return (
    <div className="relative h-full w-full" data-testid="network-graph-panel">
      <div ref={containerRef} className="h-full w-full bg-background" />

      {/* Controls */}
      <div className="absolute bottom-4 right-4 flex flex-col gap-1">
        <GraphExportButton getCy={getCy} />
        <button
          onClick={handleZoomIn}
          className="rounded bg-muted/80 px-2 py-1 text-xs text-foreground backdrop-blur hover:bg-muted"
          aria-label="Zoom in"
        >
          +
        </button>
        <button
          onClick={handleZoomOut}
          className="rounded bg-muted/80 px-2 py-1 text-xs text-foreground backdrop-blur hover:bg-muted"
          aria-label="Zoom out"
        >
          -
        </button>
        <button
          onClick={handleFit}
          className="rounded bg-muted/80 px-2 py-1 text-xs text-foreground backdrop-blur hover:bg-muted"
          aria-label="Fit graph"
        >
          Fit
        </button>
      </div>

      {/* Legend */}
      <div className="absolute left-4 top-4 flex flex-wrap gap-3 text-[10px] text-muted-foreground">
        {Object.entries(RESOURCE_COLORS).map(([type, color]) => (
          <span key={type} className="flex items-center gap-1">
            <span
              className="inline-block h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: color }}
            />
            {type}
          </span>
        ))}
      </div>

      {/* SG Inspector */}
      <SecurityGroupInspector
        sgId={selectedSg}
        onClose={() => setSelectedSg(undefined)}
      />
    </div>
  );
}
