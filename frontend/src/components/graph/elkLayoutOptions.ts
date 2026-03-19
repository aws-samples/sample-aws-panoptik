export const elkLayoutOptions = {
  name: "elk" as const,
  elk: {
    algorithm: "layered",
    "elk.direction": "RIGHT",
    "elk.spacing.nodeNode": "80",
    "elk.layered.spacing.edgeNodeBetweenLayers": "100",
    "elk.layered.spacing.nodeNodeBetweenLayers": "100",
    "elk.hierarchyHandling": "INCLUDE_CHILDREN",
    "elk.layered.considerModelOrder.strategy": "NODES_AND_EDGES",
    "elk.padding": "[top=60,left=60,bottom=60,right=60]",
  },
  fit: true,
  padding: 50,
};
