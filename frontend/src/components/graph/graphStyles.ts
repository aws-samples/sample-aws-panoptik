/**
 * Service-type color mapping for dependency graph nodes.
 * Each AWS service gets a distinct color for visual identification.
 */
export const SERVICE_COLORS: Record<string, string> = {
  // Compute
  Lambda: "#e87409",
  EC2: "#ed8b00",
  ECS: "#ed8b00",
  EKS: "#ed8b00",
  Fargate: "#ed8b00",
  // Storage
  S3: "#3f8624",
  EBS: "#3f8624",
  EFS: "#3f8624",
  // Database
  DynamoDB: "#2d72b8",
  RDS: "#2d72b8",
  ElastiCache: "#2d72b8",
  Redshift: "#2d72b8",
  // Networking
  VPC: "#8c4fff",
  Subnet: "#8c4fff",
  ELB: "#8c4fff",
  ALB: "#8c4fff",
  NLB: "#8c4fff",
  CloudFront: "#8c4fff",
  Route53: "#8c4fff",
  APIGateway: "#8c4fff",
  // Security & Identity
  IAM: "#dd344c",
  Cognito: "#dd344c",
  KMS: "#dd344c",
  SecretsManager: "#dd344c",
  SecurityHub: "#dd344c",
  WAF: "#dd344c",
  // Management & Monitoring
  CloudWatch: "#e7157b",
  CloudTrail: "#e7157b",
  Config: "#e7157b",
  SSM: "#e7157b",
  // Messaging
  SNS: "#e7157b",
  SQS: "#e7157b",
  EventBridge: "#e7157b",
  StepFunctions: "#e7157b",
};

/**
 * Service-type shape mapping for dependency graph nodes.
 */
export const SERVICE_SHAPES: Record<string, string> = {
  Lambda: "rhomboid",
  EC2: "round-rectangle",
  ECS: "round-rectangle",
  S3: "barrel",
  DynamoDB: "round-rectangle",
  RDS: "round-rectangle",
  VPC: "round-rectangle",
  IAM: "diamond",
  CloudWatch: "star",
  SNS: "round-rectangle",
  SQS: "round-rectangle",
};

const DEFAULT_NODE_COLOR = "#6b7280";

export const graphStyles: cytoscape.StylesheetStyle[] = [
  // Base node style
  {
    selector: "node",
    style: {
      label: "data(displayLabel)",
      "background-color": DEFAULT_NODE_COLOR,
      color: "#e5e7eb",
      "text-valign": "bottom",
      "text-halign": "center",
      "font-size": "10px",
      "text-margin-y": 6,
      "text-wrap": "wrap",
      "text-max-width": "100px",
      width: 36,
      height: 36,
      "border-width": 2,
      "border-color": "#374151",
    },
  },

  // Compound / parent node style (grouping containers)
  {
    selector: ":parent",
    style: {
      "background-color": "#1e293b",
      "background-opacity": 0.6,
      "border-width": 2,
      "border-color": "#475569",
      "border-style": "dashed" as cytoscape.Css.LineStyle,
      "text-valign": "top",
      "text-halign": "center",
      "font-size": "11px",
      "font-weight": "bold",
      color: "#94a3b8",
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      padding: 80 as any,
      shape: "round-rectangle",
    },
  },

  // Service-specific node colors via data attribute
  ...Object.entries(SERVICE_COLORS).map(([service, color]) => ({
    selector: `node[service='${service}']`,
    style: {
      "background-color": color,
      "border-color": color,
    },
  })),

  // Service-specific shapes
  ...Object.entries(SERVICE_SHAPES).map(([service, shape]) => ({
    selector: `node[service='${service}']`,
    style: {
      shape: shape as cytoscape.Css.NodeShape,
    },
  })),

  // Health status overlays
  {
    selector: "node[healthStatus='healthy']",
    style: {
      "border-color": "#22c55e",
      "border-width": 3,
    },
  },
  {
    selector: "node[healthStatus='warning']",
    style: {
      "border-color": "#eab308",
      "border-width": 3,
    },
  },
  {
    selector: "node[healthStatus='critical']",
    style: {
      "border-color": "#ef4444",
      "border-width": 3,
    },
  },

  // Root node emphasis
  {
    selector: "node[?isRoot]",
    style: {
      "border-width": 4,
      "border-color": "#3b82f6",
      width: 44,
      height: 44,
    },
  },

  // Edge styles
  {
    selector: "edge",
    style: {
      label: "data(label)",
      "curve-style": "bezier",
      "target-arrow-shape": "triangle",
      "arrow-scale": 0.8,
      "line-color": "#4b5563",
      "target-arrow-color": "#4b5563",
      "font-size": "8px",
      color: "#9ca3af",
      "text-rotation": "autorotate",
      "text-margin-y": -10,
      width: 1.5,
      opacity: 0.7,
    },
  },
];
