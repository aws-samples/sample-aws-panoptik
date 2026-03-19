import { useState } from "react";
import {
  useBookmarks,
  useCreateBookmark,
  useDeleteBookmark,
} from "../../lib/queries/bookmarkQueries";
import { useUiStore } from "../../stores/uiStore";
import type { ViewMode, DetailTab } from "../../types";

export function BookmarksSidebar() {
  const [showNameInput, setShowNameInput] = useState(false);
  const [bookmarkName, setBookmarkName] = useState("");
  const { data: bookmarks, isLoading } = useBookmarks();
  const createMutation = useCreateBookmark();
  const deleteMutation = useDeleteBookmark();

  const viewMode = useUiStore((s) => s.viewMode);
  const selectedRegion = useUiStore((s) => s.selectedRegion);
  const selectedResource = useUiStore((s) => s.selectedResource);
  const detailPanelTab = useUiStore((s) => s.detailPanelTab);
  const selectedAccountId = useUiStore((s) => s.selectedAccountId);
  const setViewMode = useUiStore((s) => s.setViewMode);
  const setSelectedRegion = useUiStore((s) => s.setSelectedRegion);
  const selectResource = useUiStore((s) => s.selectResource);
  const setDetailPanelTab = useUiStore((s) => s.setDetailPanelTab);
  const setSelectedAccountId = useUiStore((s) => s.setSelectedAccountId);

  const handleSave = () => {
    if (!bookmarkName.trim()) return;
    createMutation.mutate(
      {
        name: bookmarkName.trim(),
        view_state: {
          viewMode,
          selectedRegion,
          selectedResource,
          detailPanelTab,
          selectedAccountId,
        },
      },
      {
        onSuccess: () => {
          setBookmarkName("");
          setShowNameInput(false);
        },
      },
    );
  };

  const handleRestore = (viewState: Record<string, unknown>) => {
    if (viewState.viewMode) setViewMode(viewState.viewMode as ViewMode);
    if (viewState.selectedRegion !== undefined) setSelectedRegion(viewState.selectedRegion as string | null);
    if (viewState.selectedResource !== undefined) selectResource(viewState.selectedResource as string | null);
    if (viewState.detailPanelTab) setDetailPanelTab(viewState.detailPanelTab as DetailTab);
    if (viewState.selectedAccountId !== undefined) setSelectedAccountId(viewState.selectedAccountId as string | null);
  };

  return (
    <div className="border-t border-border px-2 py-2" data-testid="bookmarks-sidebar">
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs font-medium text-muted-foreground">Bookmarks</span>
        <button
          onClick={() => setShowNameInput(!showNameInput)}
          className="text-xs text-muted-foreground hover:text-foreground"
          data-testid="save-bookmark-toggle"
        >
          + Save
        </button>
      </div>

      {showNameInput && (
        <div className="flex gap-1 mb-2">
          <input
            type="text"
            value={bookmarkName}
            onChange={(e) => setBookmarkName(e.target.value)}
            placeholder="Name..."
            maxLength={100}
            className="flex-1 rounded border border-border bg-transparent px-1.5 py-0.5 text-xs text-foreground outline-none"
            data-testid="bookmark-name-input"
          />
          <button
            onClick={handleSave}
            disabled={!bookmarkName.trim()}
            className="rounded bg-primary px-1.5 py-0.5 text-xs text-primary-foreground disabled:opacity-50"
          >
            Save
          </button>
        </div>
      )}

      {isLoading ? (
        <p className="text-xs text-muted-foreground animate-pulse">Loading...</p>
      ) : (
        <div className="space-y-0.5 max-h-40 overflow-auto">
          {bookmarks?.map((bk) => (
            <div key={bk.bookmark_id} className="flex items-center gap-1">
              <button
                onClick={() => handleRestore(bk.view_state)}
                className="flex-1 truncate rounded px-1.5 py-1 text-left text-xs text-foreground hover:bg-muted"
                data-testid="bookmark-item"
              >
                {bk.name}
              </button>
              <button
                onClick={() => deleteMutation.mutate(bk.bookmark_id)}
                className="text-[10px] text-muted-foreground hover:text-destructive"
              >
                x
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
