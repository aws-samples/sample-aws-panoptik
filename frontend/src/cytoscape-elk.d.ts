declare module "cytoscape-elk" {
  import type cytoscape from "cytoscape";
  const cytoscapeElk: (cy: typeof cytoscape) => void;
  export default cytoscapeElk;
}
