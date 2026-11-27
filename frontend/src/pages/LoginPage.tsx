import { useEffect, useRef, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { apiErrorMessage } from "../lib/api";
import { isAuthenticated, LoginResponse, saveSession } from "../lib/auth";
import { loadGoogleIdentity } from "../lib/google";

const API_OFFLINE = "Não foi possível conectar à API. Verifique se o backend está rodando.";
const NOT_CONFIGURED =
  "Login com Google não configurado: defina GOOGLE_CLIENT_ID em backend/.env.";

/** Tela de login (Spec 0059): somente com a conta Google. */
export default function LoginPage() {
  const navigate = useNavigate();
  const buttonRef = useRef<HTMLDivElement>(null);
  const [error, setError] = useState<string | null>(null);
  const authenticated = isAuthenticated();

  useEffect(() => {
    if (authenticated) return;
    let cancelled = false;

    /** Troca o ID token do Google pela sessão da API. */
    async function signIn(credential: string) {
      setError(null);
      try {
        // Sem apiFetch: um 401 aqui é erro de login, não sessão expirada.
        const response = await fetch("/api/auth/google", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ credential }),
        });
        if (!response.ok) {
          setError(await apiErrorMessage(response, "Não foi possível entrar."));
          return;
        }
        saveSession((await response.json()) as LoginResponse);
        navigate("/", { replace: true });
      } catch {
        setError(API_OFFLINE);
      }
    }

    async function setup() {
      let clientId: string;
      try {
        const response = await fetch("/api/auth/config");
        if (!response.ok) throw new Error();
        clientId = ((await response.json()) as { google_client_id: string }).google_client_id;
      } catch {
        if (!cancelled) setError(API_OFFLINE);
        return;
      }
      if (!clientId) {
        if (!cancelled) setError(NOT_CONFIGURED);
        return;
      }
      try {
        const google = await loadGoogleIdentity();
        if (cancelled || !buttonRef.current) return;
        google.accounts.id.initialize({
          client_id: clientId,
          callback: (response) => void signIn(response.credential),
        });
        google.accounts.id.renderButton(buttonRef.current, {
          theme: "outline",
          size: "large",
          text: "signin_with",
          width: 300,
        });
      } catch {
        if (!cancelled) setError("Não foi possível carregar o login do Google.");
      }
    }

    void setup();
    return () => {
      cancelled = true;
    };
  }, [authenticated, navigate]);

  if (authenticated) {
    return <Navigate to="/" replace />;
  }

  return (
    <main className="auth-page">
      <div className="auth-card">
        <header>
          <h1>DataPulse</h1>
          <p>Entre com sua conta Google para analisar e compartilhar bases de dados.</p>
        </header>
        <div className="google-button" ref={buttonRef} />
        {error && (
          <p className="api-error" role="alert">
            {error}
          </p>
        )}
      </div>
    </main>
  );
}
