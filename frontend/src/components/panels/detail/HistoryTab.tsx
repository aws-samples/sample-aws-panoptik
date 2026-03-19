import { useMemo, useState } from "react";
import { useResourceHistory, useResourceHistoryDiff } from "../../../lib/queries/historyQueries";

interface HistoryTabProps {
  resourceId: string;
}

function formatDate(d: Date): string {
  return d.toISOString().split("T")[0];
}

export function HistoryTab({ resourceId }: HistoryTabProps) {
  const today = useMemo(() => new Date(), []);
  const ninetyDaysAgo = useMemo(() => {
    const d = new Date(today);
    d.setDate(d.getDate() - 90);
    return d;
  }, [today]);

  const [startDate] = useState(formatDate(ninetyDaysAgo));
  const [endDate] = useState(formatDate(today));
  const [dateA, setDateA] = useState("");
  const [dateB, setDateB] = useState("");

  const { data: history, isLoading } = useResourceHistory(resourceId, startDate, endDate);
  const { data: diffData, isLoading: diffLoading } = useResourceHistoryDiff(
    resourceId, dateA, dateB,
  );

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-8" data-testid="history-tab">
        <p className="text-sm text-muted-foreground animate-pulse">Loading history...</p>
      </div>
    );
  }

  return (
    <div className="p-4 space-y-4" data-testid="history-tab">
      <h3 className="text-sm font-semibold text-foreground">Configuration History</h3>

      {history && history.snapshots.length > 0 ? (
        <>
          <div className="max-h-32 overflow-auto rounded border border-border">
            <table className="w-full text-xs">
              <thead className="bg-muted/50">
                <tr>
                  <th className="px-2 py-1 text-left">Timestamp</th>
                  <th className="px-2 py-1 text-left">Type</th>
                  <th className="px-2 py-1 text-left">Actions</th>
                </tr>
              </thead>
              <tbody>
                {history.snapshots.map((snap, i) => (
                  <tr key={i} className="border-t border-border">
                    <td className="px-2 py-1">{snap.timestamp}</td>
                    <td className="px-2 py-1">{snap.resource_type}</td>
                    <td className="px-2 py-1">
                      <button
                        onClick={() => setDateA(snap.timestamp.split("T")[0])}
                        className="mr-1 rounded bg-muted px-1 text-[10px] hover:bg-muted/80"
                      >
                        Set A
                      </button>
                      <button
                        onClick={() => setDateB(snap.timestamp.split("T")[0])}
                        className="rounded bg-muted px-1 text-[10px] hover:bg-muted/80"
                      >
                        Set B
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {dateA && dateB && (
            <div>
              <h4 className="text-xs font-medium text-muted-foreground mb-2">
                Diff: {dateA} vs {dateB}
              </h4>
              {diffLoading ? (
                <p className="text-xs text-muted-foreground animate-pulse">Computing diff...</p>
              ) : diffData && diffData.diffs.length > 0 ? (
                <div className="max-h-40 overflow-auto rounded border border-border text-xs">
                  {diffData.diffs.map((d, i) => (
                    <div key={i} className="border-b border-border px-2 py-1">
                      <span className="font-medium text-foreground">{d.field}</span>
                      {d.before !== null && d.before !== undefined && (
                        <span className="ml-2 text-red-400">- {JSON.stringify(d.before)}</span>
                      )}
                      {d.after !== null && d.after !== undefined && (
                        <span className="ml-2 text-green-400">+ {JSON.stringify(d.after)}</span>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-muted-foreground">No differences found.</p>
              )}
            </div>
          )}
        </>
      ) : (
        <p className="text-sm text-muted-foreground">
          No configuration history available. AWS Config may not be enabled for this resource.
        </p>
      )}
    </div>
  );
}
