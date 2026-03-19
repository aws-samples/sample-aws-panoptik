import { useState } from "react";
import { apiFetchBlob } from "../../lib/api";

export function ReportExport({ frameworkId }: { frameworkId: string }) {
  const [loading, setLoading] = useState(false);

  const handleExport = async () => {
    setLoading(true);
    try {
      const blob = await apiFetchBlob(
        `/compliance/report?framework=${frameworkId}`,
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `compliance-${frameworkId}.csv`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Report export failed:", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      onClick={handleExport}
      disabled={loading}
      className="rounded bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
      data-testid="export-csv-button"
    >
      {loading ? "Exporting..." : "Export CSV"}
    </button>
  );
}
