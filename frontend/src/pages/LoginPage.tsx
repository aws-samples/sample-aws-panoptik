/** Login page with Cognito redirect. */

import { useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../lib/auth/AuthContext";
import { buildAuthUrl, isCognitoConfigured } from "../lib/auth/cognito";

export function LoginPage() {
  const { isAuthenticated, isLoading } = useAuth();
  const [error, setError] = useState<string | null>(null);

  // If already authenticated, redirect to dashboard
  if (!isLoading && isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  const handleLogin = async () => {
    try {
      const url = await buildAuthUrl();
      window.location.href = url;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to initiate login");
    }
  };

  const configured = isCognitoConfigured();

  return (
    <div className="flex h-screen items-center justify-center bg-background">
      <div className="w-full max-w-sm space-y-6 rounded-lg border border-border bg-card p-8 shadow-lg">
        <div className="text-center">
          <div className="mx-auto mb-4 h-12 w-12 rounded bg-primary flex items-center justify-center text-primary-foreground font-bold text-xl">
            P
          </div>
          <h1 className="text-2xl font-semibold text-foreground">AWS Panoptik</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Sign in to access the monitoring dashboard
          </p>
        </div>

        {error && (
          <div className="rounded bg-destructive/10 p-3 text-sm text-destructive">{error}</div>
        )}

        {configured ? (
          <button
            onClick={handleLogin}
            className="w-full rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
          >
            Sign in with Cognito
          </button>
        ) : (
          <div className="text-center text-sm text-muted-foreground">
            Auth not configured. Running in dev mode.
          </div>
        )}
      </div>
    </div>
  );
}
