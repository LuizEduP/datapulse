import { FormEvent, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { isAuthenticated } from "../lib/auth";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD_LENGTH = 8;

type FieldErrors = {
  email?: string;
  password?: string;
};

/**
 * Tela de cadastro (Spec 0003): valida e-mail e senha mínima de 8 caracteres,
 * chama `POST /api/auth/register` e, no sucesso, leva para o login com mensagem.
 */
export default function RegisterPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [apiError, setApiError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Se já existe sessão, vai direto para a home.
  if (isAuthenticated()) {
    return <Navigate to="/" replace />;
  }

  /** Valida e-mail/senha no cliente (senha ≥ 8); preenche `fieldErrors`. */
  function validate(): boolean {
    const errors: FieldErrors = {};
    const trimmedEmail = email.trim();

    if (!trimmedEmail) {
      errors.email = "Informe seu e-mail.";
    } else if (!EMAIL_REGEX.test(trimmedEmail)) {
      errors.email = "Informe um e-mail válido.";
    }

    if (!password) {
      errors.password = "Crie uma senha.";
    } else if (password.length < MIN_PASSWORD_LENGTH) {
      errors.password = `A senha deve ter no mínimo ${MIN_PASSWORD_LENGTH} caracteres.`;
    }

    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  }

  /** Envia o cadastro à API; no sucesso redireciona ao login com mensagem de êxito. */
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setApiError(null);

    if (!validate()) return;

    setLoading(true);
    try {
      const response = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim(), password }),
      });

      const data = await response.json();

      if (!response.ok) {
        // 409 (e-mail duplicado) já traz mensagem amigável da API.
        setApiError(
          typeof data.detail === "string"
            ? data.detail
            : "Não foi possível criar a conta. Verifique os campos e tente novamente.",
        );
        return;
      }

      navigate("/login", {
        replace: true,
        state: { message: "Conta criada com sucesso! Faça login para continuar." },
      });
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
          <p>Crie sua conta gratuita para começar.</p>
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
          autoComplete="new-password"
          placeholder="Mínimo de 8 caracteres"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          aria-invalid={Boolean(fieldErrors.password)}
        />
        {fieldErrors.password && <p className="field-error">{fieldErrors.password}</p>}

        {apiError && (
          <p className="api-error" role="alert">
            {apiError}
          </p>
        )}

        <button className="primary" type="submit" disabled={loading}>
          {loading ? "Criando conta..." : "Criar conta"}
        </button>

        <p className="auth-links">
          Já tem conta? <Link to="/login">Entrar</Link>
        </p>
      </form>
    </main>
  );
}
