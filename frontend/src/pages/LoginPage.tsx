import { FormEvent, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { isAuthenticated, LoginResponse, saveSession } from "../lib/auth";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

type FieldErrors = {
  email?: string;
  password?: string;
};

type LocationState = {
  message?: string;
};

/**
 * Tela de login (Spec 0004): valida os campos no cliente, chama
 * `POST /api/auth/login` e, no sucesso, guarda a sessão e entra no dashboard.
 */
export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const successMessage = (location.state as LocationState | null)?.message;
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [apiError, setApiError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Se já existe sessão, vai direto para a home.
  if (isAuthenticated()) {
    return <Navigate to="/" replace />;
  }

  /** Valida e-mail/senha no cliente; preenche `fieldErrors` e diz se pode enviar. */
  function validate(): boolean {
    const errors: FieldErrors = {};
    const trimmedEmail = email.trim();

    if (!trimmedEmail) {
      errors.email = "Informe seu e-mail.";
    } else if (!EMAIL_REGEX.test(trimmedEmail)) {
      errors.email = "Informe um e-mail válido.";
    }

    if (!password) {
      errors.password = "Informe sua senha.";
    }

    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  }

  /** Envia o login à API; no sucesso salva a sessão e navega para o dashboard. */
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setApiError(null);

    if (!validate()) return;

    setLoading(true);
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim(), password }),
      });

      const data = await response.json();

      if (!response.ok) {
        // Erro genérico vindo da API (ou mensagem amigável se a API estiver fora).
        setApiError(
          typeof data.detail === "string"
            ? data.detail
            : "Não foi possível entrar. Tente novamente.",
        );
        return;
      }

      saveSession(data as LoginResponse);
      navigate("/", { replace: true });
    } catch {
      setApiError("Não foi possível conectar à API. Verifique se o backend está rodando.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit} noValidate>
        <header>
          <h1>DataPulse</h1>
          <p>Entre para analisar e limpar suas bases de dados.</p>
        </header>

        <label htmlFor="email">E-mail</label>
        <input
          id="email"
          type="email"
          autoComplete="email"
          placeholder="voce@empresa.com"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          aria-invalid={Boolean(fieldErrors.email)}
        />
        {fieldErrors.email && <p className="field-error">{fieldErrors.email}</p>}

        <label htmlFor="password">Senha</label>
        <input
          id="password"
          type="password"
          autoComplete="current-password"
          placeholder="Sua senha"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          aria-invalid={Boolean(fieldErrors.password)}
        />
        {fieldErrors.password && <p className="field-error">{fieldErrors.password}</p>}

        {successMessage && (
          <p className="success" role="status">
            {successMessage}
          </p>
        )}

        {apiError && (
          <p className="api-error" role="alert">
            {apiError}
          </p>
        )}

        <button className="primary" type="submit" disabled={loading}>
          {loading ? "Entrando..." : "Entrar"}
        </button>

        <p className="auth-links">
          Não tem conta? <Link to="/register">Cadastre-se</Link>
        </p>

        <p className="hint">
          Apresentação local: use <strong>demo@datapulse.app</strong> /{" "}
          <strong>demo1234</strong>
        </p>
      </form>
    </main>
  );
}
