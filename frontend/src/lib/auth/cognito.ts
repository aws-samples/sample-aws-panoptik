/** Cognito OAuth2 PKCE flow helpers. */

const COGNITO_DOMAIN = import.meta.env.VITE_COGNITO_DOMAIN as string | undefined;
const CLIENT_ID = import.meta.env.VITE_COGNITO_APP_CLIENT_ID as string | undefined;
const REDIRECT_URI = import.meta.env.VITE_COGNITO_REDIRECT_URI as string | undefined;

function base64UrlEncode(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  let binary = "";
  for (const b of bytes) {
    binary += String.fromCharCode(b);
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function generateCodeVerifier(): Promise<string> {
  const buffer = new Uint8Array(32);
  crypto.getRandomValues(buffer);
  return base64UrlEncode(buffer.buffer as ArrayBuffer);
}

async function generateCodeChallenge(verifier: string): Promise<string> {
  const encoder = new TextEncoder();
  const data = encoder.encode(verifier);
  const hash = await crypto.subtle.digest("SHA-256", data);
  return base64UrlEncode(hash);
}

export async function buildAuthUrl(): Promise<string> {
  if (!COGNITO_DOMAIN || !CLIENT_ID || !REDIRECT_URI) {
    throw new Error("Cognito configuration missing. Set VITE_COGNITO_* env vars.");
  }

  const verifier = await generateCodeVerifier();
  const challenge = await generateCodeChallenge(verifier);

  // Store verifier for token exchange
  sessionStorage.setItem("pkce_verifier", verifier);

  const params = new URLSearchParams({
    response_type: "code",
    client_id: CLIENT_ID,
    redirect_uri: REDIRECT_URI,
    scope: "openid email profile",
    code_challenge_method: "S256",
    code_challenge: challenge,
  });

  return `${COGNITO_DOMAIN}/oauth2/authorize?${params.toString()}`;
}

export interface TokenResponse {
  access_token: string;
  id_token: string;
  refresh_token: string;
  expires_in: number;
  token_type: string;
}

export async function exchangeCode(code: string): Promise<TokenResponse> {
  if (!COGNITO_DOMAIN || !CLIENT_ID || !REDIRECT_URI) {
    throw new Error("Cognito configuration missing.");
  }

  const verifier = sessionStorage.getItem("pkce_verifier");
  if (!verifier) {
    throw new Error("PKCE verifier not found. Please login again.");
  }

  const body = new URLSearchParams({
    grant_type: "authorization_code",
    client_id: CLIENT_ID,
    redirect_uri: REDIRECT_URI,
    code,
    code_verifier: verifier,
  });

  const response = await fetch(`${COGNITO_DOMAIN}/oauth2/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`Token exchange failed: ${text}`);
  }

  sessionStorage.removeItem("pkce_verifier");
  return response.json() as Promise<TokenResponse>;
}

export async function refreshToken(currentRefreshToken: string): Promise<TokenResponse> {
  if (!COGNITO_DOMAIN || !CLIENT_ID) {
    throw new Error("Cognito configuration missing.");
  }

  const body = new URLSearchParams({
    grant_type: "refresh_token",
    client_id: CLIENT_ID,
    refresh_token: currentRefreshToken,
  });

  const response = await fetch(`${COGNITO_DOMAIN}/oauth2/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: body.toString(),
  });

  if (!response.ok) {
    throw new Error("Token refresh failed");
  }

  return response.json() as Promise<TokenResponse>;
}

export function buildLogoutUrl(): string {
  if (!COGNITO_DOMAIN || !CLIENT_ID) {
    return "/login";
  }

  const params = new URLSearchParams({
    client_id: CLIENT_ID,
    logout_uri: window.location.origin + "/login",
  });

  return `${COGNITO_DOMAIN}/logout?${params.toString()}`;
}

/** Parse basic user info from a JWT ID token (no validation — backend validates). */
export function parseIdToken(idToken: string): { email: string; username: string; groups: string[] } {
  try {
    const payload = JSON.parse(atob(idToken.split(".")[1]));
    return {
      email: payload.email || "",
      username: payload["cognito:username"] || payload.username || "",
      groups: payload["cognito:groups"] || [],
    };
  } catch {
    return { email: "", username: "", groups: [] };
  }
}

/** Check if Cognito auth is configured. */
export function isCognitoConfigured(): boolean {
  return Boolean(COGNITO_DOMAIN && CLIENT_ID && REDIRECT_URI);
}
