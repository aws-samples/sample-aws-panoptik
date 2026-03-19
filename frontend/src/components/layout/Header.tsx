import { AccountSelector } from "./AccountSelector";
import { SearchBar } from "./SearchBar";
import { UserMenu } from "./UserMenu";

export function Header() {
  return (
    <header className="flex h-14 items-center justify-between border-b border-border bg-header px-4">
      <div className="flex items-center gap-2">
        <img src="/nav-ico.png" alt="Panoptik" className="h-8 w-8 rounded" />
        <h1 className="text-lg font-semibold text-foreground">AWS Panoptik</h1>
      </div>
      <div className="flex items-center gap-3">
        <SearchBar />
        <AccountSelector />
        <UserMenu />
      </div>
    </header>
  );
}
