import { useCallback, useState } from "react";
import type cytoscape from "cytoscape";

interface GraphExportButtonProps {
  getCy: () => cytoscape.Core | null;
}

export function GraphExportButton({ getCy }: GraphExportButtonProps) {
  const [open, setOpen] = useState(false);

  const handleExportPng = useCallback(() => {
    const cy = getCy();
    if (!cy) return;
    const png = cy.png({ full: true, scale: 2 });
    const a = document.createElement("a");
    a.href = png;
    a.download = "dependency-graph.png";
    a.click();
    setOpen(false);
  }, [getCy]);

  const handleExportSvg = useCallback(() => {
    const cy = getCy();
    if (!cy) return;
    // cytoscape-svg extension adds svg() method at runtime
    const cyAny = cy as unknown as { svg?: (opts: { full: boolean }) => string };
    if (typeof cyAny.svg !== "function") return;
    const svg = cyAny.svg({ full: true });
    const blob = new Blob([svg], { type: "image/svg+xml" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "dependency-graph.svg";
    a.click();
    URL.revokeObjectURL(url);
    setOpen(false);
  }, [getCy]);

  return (
    <div className="relative" data-testid="graph-export-button">
      <button
        onClick={() => setOpen(!open)}
        className="rounded bg-muted/80 px-2 py-1 text-xs text-foreground backdrop-blur hover:bg-muted"
        aria-label="Export graph"
      >
        Export
      </button>
      {open && (
        <div className="absolute right-0 top-full mt-1 rounded border border-border bg-background shadow-lg">
          <button
            onClick={handleExportPng}
            className="block w-full px-3 py-1.5 text-left text-xs text-foreground hover:bg-muted"
          >
            PNG
          </button>
          <button
            onClick={handleExportSvg}
            className="block w-full px-3 py-1.5 text-left text-xs text-foreground hover:bg-muted"
          >
            SVG
          </button>
        </div>
      )}
    </div>
  );
}
