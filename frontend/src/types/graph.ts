export interface GraphNode {
  id: string;
  resource_type: string;
  name: string;
  region: string;
  health_status: string;
  service: string;
}

export interface GraphEdge {
  source: string;
  target: string;
  relationship_type: string;
}

export interface DependencyGraph {
  root_id: string;
  nodes: GraphNode[];
  edges: GraphEdge[];
}
