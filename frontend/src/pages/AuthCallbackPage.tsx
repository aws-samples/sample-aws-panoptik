/** OAuth2 callback handler — exchanges auth code for tokens. */

import { useEffect, useRef, useState } from "react";
import { Navigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../lib/auth/AuthContext";
import { exchangeCode } from "../lib/auth/cognito";

export function AuthCallbackPage() {
  const [searchParams] = useSearchParams();
  const { handleTokenResponse, isAuthenticated } = useAuth();
  const [exchangeComplete, setExchangeComplete] = useState(false);
  const exchangeAttempted = useRef(false);
  const [error, setError] = useState<string | null>(() => {
    const errorParam = searchParams.get("error");
    if (errorParam) {
      return `Auth error: ${errorParam} — ${searchParams.get("error_description") || ""}`;
    }
    if (!searchParams.get("code")) {
      return "No authorization code received.";
    }
    return null;
  });

  useEffect(() => {
    const code = searchParams.get("code");

    if (!code || exchangeAttempted.current) {
      return;
    }

    exchangeAttempted.current = true;

    exchangeCode(code)
      .then((tokens) => {
        handleTokenResponse(tokens);
        setExchangeComplete(true);
      })
      .catch((e) => {
        console.error("[AuthCallback] Token exchange failed:", e);
        setError(e instanceof Error ? e.message : "Token exchange failed");
      });
  }, [searchParams, handleTokenResponse]);

  // Navigate only after auth state has fully propagated
  if (exchangeComplete && isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  if (error) {
    return (
      <div className="flex h-screen items-center justify-center bg-background">
        <div className="w-full max-w-sm space-y-4 rounded-lg border border-border bg-card p-8">
          <h2 className="text-lg font-semibold text-destructive">Authentication Error</h2>
          <p className="text-sm text-muted-foreground">{error}</p>
          <a
            href="/login"
            className="block text-center text-sm text-primary underline hover:no-underline"
          >
            Return to login
          </a>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen items-center justify-center bg-background">
      <div className="text-muted-foreground">Completing sign-in...</div>
    </div>
  );
}
