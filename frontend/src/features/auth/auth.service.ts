import { apiGet, apiPost, setAuthToken } from "@shared/services/apiClient";
import { localStore } from "@shared/services/localStore";
import type { AuthSession, LoginPayload, OAuthProvider, RegisterPayload } from "@shared/types";

interface OAuthInitResponse {
  authorizeUrl: string;
}

export async function login(payload: LoginPayload): Promise<AuthSession> {
  const session = await apiPost<AuthSession>("/auth/login", payload);
  setAuthToken(session.accessToken);
  localStore.setUser(session.user);
  return session;
}

export async function register(payload: RegisterPayload): Promise<AuthSession> {
  const session = await apiPost<AuthSession>("/auth/register", payload);
  setAuthToken(session.accessToken);
  localStore.setUser(session.user);
  return session;
}

/** UC01: redirect the browser to the provider; the backend callback returns to #/login?oauthToken=… */
export async function startOAuth(provider: OAuthProvider): Promise<void> {
  const response = await apiGet<OAuthInitResponse>(`/auth/oauth/${provider}`);
  window.location.assign(response.authorizeUrl);
}

/** Finish an OAuth login: store the token handed back by the callback and load the profile. */
export async function completeOAuth(token: string): Promise<AuthSession["user"]> {
  setAuthToken(token);
  const user = await apiGet<AuthSession["user"]>("/auth/me");
  localStore.setUser(user);
  return user;
}

export async function resetPassword(token: string, password: string): Promise<{ message?: string }> {
  return apiPost<{ message?: string }>("/auth/reset-password", { token, password });
}

export async function requestPasswordReset(email: string): Promise<{ message?: string }> {
  return apiPost<{ message?: string }>("/auth/forgot-password", { email });
}

export function logout(): void {
  setAuthToken(null);
  localStore.setUser(null);
}

export const authService = {
  login,
  register,
  startOAuth,
  completeOAuth,
  requestPasswordReset,
  resetPassword,
  logout,
};
