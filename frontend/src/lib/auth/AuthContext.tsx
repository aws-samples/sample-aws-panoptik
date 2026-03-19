/** Auth context — provides user state, tokens, and auth actions. */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { setAccessTokenGetter } from "../api";
import {
  buildLogoutUrl,
  isCognitoConfigured,
  parseIdToken,
  refreshToken as refreshCognitoToken,
  type TokenResponse,
} from "./cognito";

interface AuthUser {
  email: string;
  username: string;
  groups: string[];
}

interface AuthContextValue {
  user: AuthUser | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  accessToken: string | null;
  login: () => void;
  logout: () => void;
  handleTokenResponse: (tokens: TokenResponse) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const REFRESH_TOKEN_KEY = "panoptik_refresh_token";

export function AuthProvider({ children }: { children: ReactNode }) {
  const isDevMode = !isCognitoConfigured();
  const hasStoredRefresh = Boolean(localStorage.getItem(REFRESH_TOKEN_KEY));
  const [user, setUser] = useState<AuthUser | null>(
    isDevMode ? { email: "dev@panoptik.local", username: "dev-user", groups: ["panoptik-admin"] } : null,
  );
  const [accessToken, setAccessToken] = useState<string | null>(isDevMode ? "dev-token" : null);
  const [isLoading, setIsLoading] = useState(!isDevMode && hasStoredRefresh);

  // Use a ref to break the circular dependency between handleTokenResponse and tryRefresh
  const tryRefreshRef = useRef<(() => Promise<boolean>) | undefined>(undefined);

  // Wire up token getter for api.ts — use a ref so the getter is set
  // synchronously once (before any useEffect/TanStack Query fires),
  // avoiding 401s from missing tokens on first render.
  const tokenRef = useRef(accessToken);
  // eslint-disable-next-line react-hooks/refs
  tokenRef.current = accessToken;
  useMemo(() => {
    // eslint-disable-next-line react-hooks/refs
    setAccessTokenGetter(() => tokenRef.current);
  }, []);

  const handleTokenResponse = useCallback((tokens: TokenResponse) => {
    setAccessToken(tokens.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);

    const userInfo = parseIdToken(tokens.id_token);
    setUser(userInfo);

    // Schedule token refresh before expiry (refresh at 80% of lifetime)
    const refreshMs = tokens.expires_in * 800;
    setTimeout(() => {
      tryRefreshRef.current?.();
    }, refreshMs);
  }, []);

  const tryRefresh = useCallback(async () => {
    const storedRefresh = localStorage.getItem(REFRESH_TOKEN_KEY);
    if (!storedRefresh) {
      setIsLoading(false);
      return false;
    }

    try {
      const tokens = await refreshCognitoToken(storedRefresh);
      // Cognito refresh response may not include a new refresh_token
      const fullTokens: TokenResponse = {
        ...tokens,
        refresh_token: tokens.refresh_token || storedRefresh,
      };
      handleTokenResponse(fullTokens);
      setIsLoading(false);
      return true;
    } catch {
      // Refresh failed — clear state
      localStorage.removeItem(REFRESH_TOKEN_KEY);
      setUser(null);
      setAccessToken(null);
      setIsLoading(false);
      return false;
    }
  }, [handleTokenResponse]);

  // Keep ref in sync via effect to avoid ref writes during render
  useEffect(() => {
    tryRefreshRef.current = tryRefresh;
  }, [tryRefresh]);

  useEffect(() => {
    // On mount, try to restore session from refresh token
    if (isDevMode) {
      return;
    }

    const storedRefresh = localStorage.getItem(REFRESH_TOKEN_KEY);
    if (!storedRefresh) {
      return;
    }

    let cancelled = false;
    refreshCognitoToken(storedRefresh).then(
      (tokens) => {
        if (cancelled) return;
        const fullTokens: TokenResponse = {
          ...tokens,
          refresh_token: tokens.refresh_token || storedRefresh,
        };
        handleTokenResponse(fullTokens);
        setIsLoading(false);
      },
      (err) => {
        if (cancelled) return;
        console.warn("[AuthContext] Session refresh failed, clearing auth state:", err);
        localStorage.removeItem(REFRESH_TOKEN_KEY);
        setUser(null);
        setAccessToken(null);
        setIsLoading(false);
      },
    );

    return () => { cancelled = true; };
  }, [isDevMode, handleTokenResponse]);

  const login = useCallback(() => {
    // Redirect handled by LoginPage
    window.location.href = "/login";
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(REFRESH_TOKEN_KEY);
    setUser(null);
    setAccessToken(null);

    if (isCognitoConfigured()) {
      window.location.href = buildLogoutUrl();
    } else {
      window.location.href = "/login";
    }
  }, []);

  const value = useMemo(
    () => ({
      user,
      isAuthenticated: user !== null,
      isLoading,
      accessToken,
      login,
      logout,
      handleTokenResponse,
    }),
    [user, isLoading, accessToken, login, logout, handleTokenResponse],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
