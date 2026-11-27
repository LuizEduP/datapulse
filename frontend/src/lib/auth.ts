export type SessionUser = {
  id: number;
  email: string;
  name: string;
  picture: string | null;
};

export type LoginResponse = {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: SessionUser;
};

const ACCESS_TOKEN_KEY = "datapulse.access_token";
const USER_KEY = "datapulse.user";

/** Persiste a sessão devolvida pelo login (token da API + usuário) no localStorage. */
export function saveSession(data: LoginResponse): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, data.access_token);
  localStorage.setItem(USER_KEY, JSON.stringify(data.user));
}

/** Devolve o access token da sessão atual, ou null se ninguém logou. */
export function getAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

/** Devolve o usuário logado salvo no login — null se ausente/corrompido. */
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

/** Encerra a sessão: apaga token e usuário do localStorage. */
export function clearSession(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  localStorage.removeItem("datapulse.refresh_token"); // resto de versões antigas
}
