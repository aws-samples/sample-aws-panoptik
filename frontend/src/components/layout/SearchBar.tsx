import { useCallback, useEffect, useRef, useState } from "react";
import { useSearch } from "../../lib/queries/searchQueries";
import { useUiStore } from "../../stores/uiStore";

const MAX_HISTORY = 10;
const HISTORY_KEY = "panoptik-search-history";

function getSearchHistory(): string[] {
  try {
    const raw = localStorage.getItem(HISTORY_KEY);
    return raw ? (JSON.parse(raw) as string[]).slice(0, MAX_HISTORY) : [];
  } catch {
    return [];
  }
}

function saveSearchHistory(query: string) {
  try {
    const history = getSearchHistory().filter((h) => h !== query);
    history.unshift(query);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(history.slice(0, MAX_HISTORY)));
  } catch {
    // localStorage unavailable
  }
}

export function SearchBar() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const selectResource = useUiStore((s) => s.selectResource);
  const { mutate: doSearch, data: results, isPending } = useSearch();

  // Cmd+K to open
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setOpen((prev) => !prev);
      }
      if (e.key === "Escape") {
        setOpen(false);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  const handleSubmit = useCallback(
    (e: React.FormEvent) => {
      e.preventDefault();
      if (!query.trim()) return;
      saveSearchHistory(query.trim());
      doSearch(query.trim());
    },
    [query, doSearch],
  );

  const handleResultClick = useCallback(
    (resourceId: string) => {
      selectResource(resourceId);
      setOpen(false);
    },
    [selectResource],
  );

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="flex items-center gap-2 rounded-md border border-border bg-muted/50 px-3 py-1.5 text-xs text-muted-foreground hover:bg-muted"
        data-testid="search-trigger"
      >
        <span>Search...</span>
        <kbd className="rounded bg-background px-1.5 py-0.5 text-[10px] font-mono">
          {navigator.platform.includes("Mac") ? "\u2318" : "Ctrl"}K
        </kbd>
      </button>
    );
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[15vh] bg-black/40" data-testid="search-overlay">
      <div className="w-full max-w-lg rounded-lg border border-border bg-background shadow-lg">
        <form onSubmit={handleSubmit} className="flex items-center border-b border-border px-4 py-3">
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search resources... (e.g., 'show me all EC2 instances in us-east-1')"
            className="flex-1 bg-transparent text-sm text-foreground outline-none placeholder:text-muted-foreground"
            data-testid="search-input"
          />
          {isPending && (
            <span className="text-xs text-muted-foreground animate-pulse">Searching...</span>
          )}
        </form>
        <div className="max-h-64 overflow-auto p-2">
          {results && results.resources.length > 0 ? (
            <ul className="space-y-1">
              {results.resources.map((r, i) => (
                <li key={i}>
                  <button
                    onClick={() => handleResultClick(String(r.resource_id ?? r.name ?? ""))}
                    className="w-full rounded px-3 py-2 text-left text-sm hover:bg-muted"
                    data-testid="search-result"
                  >
                    <span className="font-medium text-foreground">{String(r.name ?? "Unknown")}</span>
                    <span className="ml-2 text-xs text-muted-foreground">{String(r.service ?? "")}</span>
                    <span className="ml-2 text-xs text-muted-foreground">{String(r.region ?? "")}</span>
                  </button>
                </li>
              ))}
            </ul>
          ) : results && results.resources.length === 0 ? (
            <p className="p-3 text-center text-sm text-muted-foreground">No resources found.</p>
          ) : (
            <div className="p-3">
              <p className="text-xs text-muted-foreground mb-2">Recent searches</p>
              {getSearchHistory().map((h, i) => (
                <button
                  key={i}
                  onClick={() => {
                    setQuery(h);
                    doSearch(h);
                  }}
                  className="block w-full rounded px-2 py-1 text-left text-sm text-foreground hover:bg-muted"
                >
                  {h}
                </button>
              ))}
            </div>
          )}
        </div>
        <div className="flex justify-end border-t border-border px-4 py-2">
          <button
            onClick={() => setOpen(false)}
            className="text-xs text-muted-foreground hover:text-foreground"
          >
            Close (Esc)
          </button>
        </div>
      </div>
    </div>
  );
}
