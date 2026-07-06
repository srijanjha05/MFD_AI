export function Skeleton({ className = "" }) {
  return <div className={`animate-pulse bg-ce-elevated rounded-lg ${className}`} />;
}

export function CardSkeleton() {
  return (
    <div className="bg-ce-card border border-ce-border rounded-xl p-6">
      <Skeleton className="h-4 w-1/3 mb-4" />
      <Skeleton className="h-8 w-1/2 mb-2" />
      <Skeleton className="h-3 w-2/3" />
    </div>
  );
}

export function MentionCardSkeleton() {
  return (
    <div className="bg-ce-card border border-ce-border rounded-xl p-5 border-l-4 border-l-ce-border">
      <Skeleton className="h-3 w-1/4 mb-3" />
      <Skeleton className="h-4 w-3/4 mb-2" />
      <Skeleton className="h-3 w-full mb-1" />
      <Skeleton className="h-3 w-2/3" />
    </div>
  );
}
