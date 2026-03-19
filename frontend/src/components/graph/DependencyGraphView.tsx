import { motion } from "motion/react";
import { useResourceDependencies } from "../../lib/queries/resourceDetailQueries";
import { useUiStore } from "../../stores/uiStore";
import { GraphPanel } from "./GraphPanel";

interface DependencyGraphViewProps {
  resourceId: string;
}

export function DependencyGraphView({ resourceId }: DependencyGraphViewProps) {
  const { data: graph, isLoading } = useResourceDependencies(resourceId);
  const setViewMode = useUiStore((s) => s.setViewMode);

  if (isLoading) {
    return (
      <div className="flex h-full items-center justify-center bg-background" data-testid="dependency-graph-view">
        <p className="text-sm text-muted-foreground">Loading dependency graph...</p>
      </div>
    );
  }

  if (!graph || graph.nodes.length === 0) {
    return (
      <div className="flex h-full items-center justify-center bg-background" data-testid="dependency-graph-view">
        <p className="text-sm text-muted-foreground">No dependency data available.</p>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ width: 0, opacity: 0 }}
      animate={{ width: "45%", opacity: 1 }}
      exit={{ width: 0, opacity: 0 }}
      transition={{ duration: 0.3, ease: "easeInOut" }}
      className="relative h-full border-l border-border"
      data-testid="dependency-graph-view"
    >
      <div className="absolute left-4 top-2 z-10 flex items-center gap-2">
        <h3 className="text-sm font-medium text-foreground">Dependency Graph</h3>
        <button
          onClick={() => setViewMode("map")}
          className="rounded bg-muted px-2 py-1 text-xs text-foreground hover:bg-muted/80"
        >
          Collapse
        </button>
      </div>
      <GraphPanel graph={graph} />
    </motion.div>
  );
}
