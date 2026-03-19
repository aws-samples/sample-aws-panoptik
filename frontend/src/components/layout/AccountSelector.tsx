import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../../lib/api";
import { useUiStore } from "../../stores/uiStore";

interface Account {
  account_id: string;
  name: string;
  enabled: boolean;
}

interface AccountListResponse {
  accounts: Account[];
}

export function AccountSelector() {
  const selectedAccountId = useUiStore((s) => s.selectedAccountId);
  const setSelectedAccountId = useUiStore((s) => s.setSelectedAccountId);

  const { data } = useQuery<AccountListResponse>({
    queryKey: ["accounts"],
    queryFn: () => apiFetch<AccountListResponse>("/accounts"),
    staleTime: 300_000,
  });

  const accounts = data?.accounts ?? [];

  if (accounts.length <= 1) {
    return null;
  }

  return (
    <select
      value={selectedAccountId ?? "all"}
      onChange={(e) =>
        setSelectedAccountId(e.target.value === "all" ? null : e.target.value)
      }
      className="rounded border border-border bg-background px-2 py-1 text-xs text-foreground"
      aria-label="Select AWS account"
      data-testid="account-selector"
    >
      <option value="all">All Accounts</option>
      {accounts
        .filter((a) => a.enabled)
        .map((a) => (
          <option key={a.account_id} value={a.account_id}>
            {a.name} ({a.account_id})
          </option>
        ))}
    </select>
  );
}
