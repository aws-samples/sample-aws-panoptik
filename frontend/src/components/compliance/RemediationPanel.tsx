import { useState } from "react";

export function RemediationPanel({
  remediation,
  iacSnippet,
}: {
  remediation: string;
  iacSnippet: string | null;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback: ignore clipboard errors in non-secure contexts
    }
  };

  return (
    <div data-testid="remediation-panel">
      <h4 className="mb-2 text-sm font-medium text-foreground">Remediation</h4>
      <p className="mb-3 text-sm text-muted-foreground">{remediation}</p>

      {iacSnippet && (
        <div>
          <div className="mb-1 flex items-center justify-between">
            <h4 className="text-sm font-medium text-foreground">
              IaC Snippet
            </h4>
            <button
              onClick={() => handleCopy(iacSnippet)}
              className="rounded bg-muted px-2 py-1 text-xs text-muted-foreground hover:text-foreground"
            >
              {copied ? "Copied!" : "Copy"}
            </button>
          </div>
          <pre className="overflow-x-auto rounded bg-muted p-3 text-xs text-foreground">
            <code>{iacSnippet}</code>
          </pre>
        </div>
      )}
    </div>
  );
}
