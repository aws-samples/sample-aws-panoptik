import { useCallback, useRef, type ReactNode } from "react";
import { useUiStore } from "../../stores/uiStore";

interface ResizablePanelProps {
  top: ReactNode;
  bottom: ReactNode;
}

export function ResizablePanel({ top, bottom }: ResizablePanelProps) {
  const panelSplitRatio = useUiStore((s) => s.panelSplitRatio);
  const setPanelSplitRatio = useUiStore((s) => s.setPanelSplitRatio);
  const containerRef = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);

  const handlePointerDown = useCallback(
    (e: React.PointerEvent) => {
      e.preventDefault();
      dragging.current = true;
      (e.target as HTMLElement).setPointerCapture(e.pointerId);
    },
    [],
  );

  const handlePointerMove = useCallback(
    (e: React.PointerEvent) => {
      if (!dragging.current || !containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const ratio = (e.clientY - rect.top) / rect.height;
      setPanelSplitRatio(ratio);
    },
    [setPanelSplitRatio],
  );

  const handlePointerUp = useCallback(() => {
    dragging.current = false;
  }, []);

  const topPercent = `${panelSplitRatio * 100}%`;
  const bottomPercent = `${(1 - panelSplitRatio) * 100}%`;

  return (
    <div ref={containerRef} className="flex h-full flex-col" data-testid="resizable-panel">
      <div style={{ height: topPercent }} className="min-h-[30%] flex-none overflow-hidden">
        {top}
      </div>
      <div
        role="separator"
        aria-orientation="horizontal"
        className="h-1.5 cursor-ns-resize bg-border hover:bg-primary/50 active:bg-primary"
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        data-testid="resize-handle"
      />
      <div style={{ height: bottomPercent }} className="min-h-[20%] flex-none overflow-auto">
        {bottom}
      </div>
    </div>
  );
}
