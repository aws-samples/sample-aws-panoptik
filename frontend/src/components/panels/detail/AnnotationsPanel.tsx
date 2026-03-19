import { useState } from "react";
import {
  useAnnotations,
  useCreateAnnotation,
  useDeleteAnnotation,
} from "../../../lib/queries/annotationQueries";

interface AnnotationsPanelProps {
  resourceId: string;
}

export function AnnotationsPanel({ resourceId }: AnnotationsPanelProps) {
  const [newText, setNewText] = useState("");
  const { data: annotations, isLoading } = useAnnotations(resourceId);
  const createMutation = useCreateAnnotation(resourceId);
  const deleteMutation = useDeleteAnnotation(resourceId);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newText.trim()) return;
    createMutation.mutate(newText.trim(), {
      onSuccess: () => setNewText(""),
    });
  };

  return (
    <div className="border-t border-border px-4 py-3" data-testid="annotations-panel">
      <h4 className="text-xs font-medium text-muted-foreground mb-2">Notes</h4>

      {isLoading ? (
        <p className="text-xs text-muted-foreground animate-pulse">Loading notes...</p>
      ) : annotations && annotations.length > 0 ? (
        <div className="space-y-2 mb-3 max-h-32 overflow-auto">
          {annotations.map((ann) => (
            <div key={ann.annotation_id} className="flex items-start gap-2 text-xs">
              <div className="flex-1">
                <p className="text-foreground">{ann.text}</p>
                <p className="text-[10px] text-muted-foreground">
                  {ann.user_name} - {new Date(ann.created_at).toLocaleDateString()}
                </p>
              </div>
              <button
                onClick={() => deleteMutation.mutate(ann.annotation_id)}
                className="text-muted-foreground hover:text-destructive text-[10px]"
              >
                x
              </button>
            </div>
          ))}
        </div>
      ) : null}

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          value={newText}
          onChange={(e) => setNewText(e.target.value)}
          placeholder="Add a note..."
          maxLength={2000}
          className="flex-1 rounded border border-border bg-transparent px-2 py-1 text-xs text-foreground outline-none placeholder:text-muted-foreground"
          data-testid="annotation-input"
        />
        <button
          type="submit"
          disabled={createMutation.isPending || !newText.trim()}
          className="rounded bg-primary px-2 py-1 text-xs text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
        >
          Add
        </button>
      </form>
    </div>
  );
}
