export type SessionUser = {
  id: number;
  email: string;
};

export type LoginResponse = {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: SessionUser;
};

const ACCESS_TOKEN_KEY = "datapulse.access_token";
const REFRESH_TOKEN_KEY = "datapulse.refresh_token";
const USER_KEY = "datapulse.user";

/** Persiste a sessão devolvida pelo login (tokens JWT + usuário) no localStorage. */
export function saveSession(data: LoginResponse): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, data.access_token);
  localStorage.setItem(REFRESH_TOKEN_KEY, data.refresh_token);
  localStorage.setItem(USER_KEY, JSON.stringify(data.user));
}

/** Devolve o access token JWT da sessão atual, ou null se ninguém logou. */
export function getAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

/** Devolve o usuário logado (id/e-mail) salvo no login — null se ausente/corrompido. */
export function getSessionUser(): SessionUser | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as SessionUser;
  } catch {
    return null;
  }
}

/** true quando existe access token — usado pelo guard de rotas (`RequireAuth`). */
export function isAuthenticated(): boolean {
  return getAccessToken() !== null;
}

/** Encerra a sessão: apaga tokens e usuário do localStorage (logout local). */
export function clearSession(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}
