import { useEffect, useRef, useCallback } from "react";
import cytoscape from "cytoscape";
import cytoscapeElk from "cytoscape-elk";
import type { DependencyGraph, GraphNode } from "../../types/graph";
import { graphStyles, SERVICE_COLORS } from "./graphStyles";
import { elkLayoutOptions } from "./elkLayoutOptions";
import { useUiStore } from "../../stores/uiStore";
import { GraphExportButton } from "./GraphExportButton";

// Register ELK layout extension (idempotent — cytoscape ignores duplicate registrations)
cytoscapeElk(cytoscape);

interface GraphPanelProps {
  graph: DependencyGraph;
  highlightNodes?: Set<string>;
}

/**
 * Derive a short service name from resource_type for grouping and display.
 * E.g. "AWS::Lambda::Function" -> "Lambda", "ec2-instance" -> "EC2"
 */
function deriveService(node: GraphNode): string {
  // If the backend already provides a service field, prefer it
  if (node.service) return node.service;

  const rt = node.resource_type.toLowerCase();

  // AWS Config style: "AWS::Service::Resource"
  const cfnMatch = node.resource_type.match(/^AWS::(\w+)::/);
  if (cfnMatch) return cfnMatch[1];

  // Heuristic mapping
  if (rt.includes("lambda")) return "Lambda";
  if (rt.includes("ec2") || rt.includes("instance")) return "EC2";
  if (rt.includes("ecs")) return "ECS";
  if (rt.includes("eks")) return "EKS";
  if (rt.includes("s3") || rt.includes("bucket")) return "S3";
  if (rt.includes("dynamo")) return "DynamoDB";
  if (rt.includes("rds")) return "RDS";
  if (rt.includes("elasticache") || rt.includes("redis")) return "ElastiCache";
  if (rt.includes("vpc")) return "VPC";
  if (rt.includes("subnet")) return "Subnet";
  if (rt.includes("elb") || rt.includes("load")) return "ELB";
  if (rt.includes("cloudfront")) return "CloudFront";
  if (rt.includes("iam") || rt.includes("role") || rt.includes("policy")) return "IAM";
  if (rt.includes("kms")) return "KMS";
  if (rt.includes("secret")) return "SecretsManager";
  if (rt.includes("cloudwatch") || rt.includes("alarm") || rt.includes("log")) return "CloudWatch";
  if (rt.includes("sns")) return "SNS";
  if (rt.includes("sqs")) return "SQS";
  if (rt.includes("api") && rt.includes("gateway")) return "APIGateway";
  if (rt.includes("route53")) return "Route53";
  if (rt.includes("cognito")) return "Cognito";
  if (rt.includes("waf")) return "WAF";
  if (rt.includes("config")) return "Config";
  if (rt.includes("ssm")) return "SSM";

  return node.resource_type;
}

/**
 * Build a display label: "ServiceType\nResourceName"
 */
function buildLabel(node: GraphNode, service: string): string {
  const name = node.name || node.id;
  // Truncate long names
  const shortName = name.length > 30 ? name.slice(0, 27) + "..." : name;
  return `${service}\n${shortName}`;
}

/**
 * Group nodes by service into compound parent nodes.
 * Only creates groups for services with 2+ nodes.
 */
function buildCompoundElements(
  nodes: GraphNode[],
  rootId: string,
): { elements: cytoscape.ElementDefinition[]; usedServices: Set<string> } {
  const serviceMap = new Map<string, GraphNode[]>();
  const usedServices = new Set<string>();

  for (const node of nodes) {
    const service = deriveService(node);
    usedServices.add(service);
    if (!serviceMap.has(service)) serviceMap.set(service, []);
    serviceMap.get(service)!.push(node);
  }

  const elements: cytoscape.ElementDefinition[] = [];

  // Create compound parent nodes for groups of 2+
  for (const [service, groupNodes] of serviceMap) {
    if (groupNodes.length >= 2) {
      elements.push({
        data: {
          id: `group-${service}`,
          label: service,
          displayLabel: service,
        },
      });
    }
  }

  // Create child nodes
  for (const node of nodes) {
    const service = deriveService(node);
    const group = serviceMap.get(service);
    const hasParent = group && group.length >= 2;

    elements.push({
      data: {
        id: node.id,
        label: node.name || node.id,
        displayLabel: buildLabel(node, service),
        type: node.resource_type,
        healthStatus: node.health_status,
        service,
        isRoot: node.id === rootId,
        ...(hasParent ? { parent: `group-${service}` } : {}),
      },
    });
  }

  return { elements, usedServices };
}

export function GraphPanel({ graph, highlightNodes }: GraphPanelProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);
  const selectResource = useUiStore((s) => s.selectResource);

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

    const { elements: nodeElements, usedServices } = buildCompoundElements(graph.nodes, graph.root_id);

    const edgeElements: cytoscape.ElementDefinition[] = graph.edges.map((edge) => ({
      data: {
        source: edge.source,
        target: edge.target,
        label: edge.relationship_type,
      },
    }));

    // Filter out edges referencing missing nodes
    const nodeIds = new Set(graph.nodes.map((n) => n.id));
    const validEdges = edgeElements.filter(
      (el) => nodeIds.has(el.data.source as string) && nodeIds.has(el.data.target as string),
    );

    const cy = cytoscape({
      container: containerRef.current,
      elements: [...nodeElements, ...validEdges],
      style: graphStyles,
      layout: elkLayoutOptions,
      userZoomingEnabled: true,
      userPanningEnabled: true,
    });

    // Apply blast radius highlighting
    if (highlightNodes && highlightNodes.size > 0) {
      cy.nodes().forEach((node) => {
        if (highlightNodes.has(node.id())) {
          node.style("background-color", "#ef4444");
          node.style("border-color", "#dc2626");
        }
      });
    }

    cy.on("tap", "node", (evt) => {
      const nodeId = evt.target.id();
      // Don't select compound group nodes
      if (!nodeId.startsWith("group-")) {
        selectResource(nodeId);
      }
    });

    cyRef.current = cy;

    // Store used services for legend reference
    containerRef.current.dataset.usedServices = JSON.stringify([...usedServices]);

    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, [graph, selectResource, highlightNodes]);

  // Build legend from services present in the graph
  const legendServices = graph.nodes.reduce<Set<string>>((acc, node) => {
    acc.add(deriveService(node));
    return acc;
  }, new Set());

  return (
    <div className="relative h-full w-full" data-testid="graph-panel">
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

      {/* Legend — service types + health status */}
      <div className="absolute left-4 top-4 rounded-lg border border-border/50 bg-background/80 p-2 backdrop-blur">
        <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">Services</p>
        <div className="flex flex-wrap gap-x-3 gap-y-1">
          {[...legendServices].sort().map((service) => (
            <span key={service} className="flex items-center gap-1 text-[10px] text-muted-foreground">
              <span
                className="inline-block h-2.5 w-2.5 rounded-sm"
                style={{ backgroundColor: SERVICE_COLORS[service] || "#6b7280" }}
              />
              {service}
            </span>
          ))}
        </div>
        <p className="mb-1 mt-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">Health</p>
        <div className="flex gap-3">
          <span className="flex items-center gap-1 text-[10px] text-muted-foreground">
            <span className="inline-block h-2.5 w-2.5 rounded-full border-2 border-[#22c55e] bg-transparent" />healthy
          </span>
          <span className="flex items-center gap-1 text-[10px] text-muted-foreground">
            <span className="inline-block h-2.5 w-2.5 rounded-full border-2 border-[#eab308] bg-transparent" />warning
          </span>
          <span className="flex items-center gap-1 text-[10px] text-muted-foreground">
            <span className="inline-block h-2.5 w-2.5 rounded-full border-2 border-[#ef4444] bg-transparent" />critical
          </span>
        </div>
      </div>
    </div>
  );
}
