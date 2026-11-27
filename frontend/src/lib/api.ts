import { clearSession, getAccessToken } from "./auth";

/** `fetch` para a API com o token da sessão; sessão expirada volta ao login. */
export async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getAccessToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`/api${path}`, { ...init, headers });
  if (response.status === 401) {
    clearSession();
    window.location.assign("/login");
  }
  return response;
}

/** Mensagem de erro enviada pela API, ou o texto alternativo. */
export async function apiErrorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const data = await response.json();
    return typeof data.detail === "string" ? data.detail : fallback;
  } catch {
    return fallback;
  }
}
