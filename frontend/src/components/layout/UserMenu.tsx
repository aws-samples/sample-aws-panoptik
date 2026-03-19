/** User menu — shows username and logout button in header. */

import { useAuth } from "../../lib/auth/AuthContext";

export function UserMenu() {
  const { user, isAuthenticated, logout } = useAuth();

  if (!isAuthenticated || !user) {
    return null;
  }

  return (
    <div className="flex items-center gap-3">
      <span className="text-sm text-muted-foreground">{user.email || user.username}</span>
      <button
        onClick={logout}
        className="rounded-md border border-border px-3 py-1 text-xs text-muted-foreground hover:bg-muted transition-colors"
      >
        Logout
      </button>
    </div>
  );
}
