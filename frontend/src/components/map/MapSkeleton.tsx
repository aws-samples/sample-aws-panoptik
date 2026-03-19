import { Skeleton } from "../ui/Skeleton";

export function MapSkeleton() {
  return (
    <div className="relative flex h-full w-full items-center justify-center bg-background">
      <Skeleton className="absolute inset-0" />
      <p className="relative z-10 text-sm text-muted-foreground">
        Loading map...
      </p>
    </div>
  );
}
