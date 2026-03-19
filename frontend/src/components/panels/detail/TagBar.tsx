interface TagBarProps {
  tags: Record<string, string>;
  onTagClick?: (key: string, value: string) => void;
}

export function TagBar({ tags, onTagClick }: TagBarProps) {
  const entries = Object.entries(tags);
  if (entries.length === 0) return null;

  return (
    <div className="flex gap-1.5 overflow-x-auto pb-1" data-testid="tag-bar">
      {entries.map(([key, value]) => (
        <button
          key={key}
          onClick={() => onTagClick?.(key, value)}
          className="inline-flex shrink-0 items-center rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground hover:bg-muted/80"
          title={`${key}=${value}`}
        >
          <span className="font-medium">{key}</span>
          <span className="mx-0.5">=</span>
          <span>{value}</span>
        </button>
      ))}
    </div>
  );
}
