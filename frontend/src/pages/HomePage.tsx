import { useNavigate } from "react-router-dom";
import { clearSession, getSessionUser } from "../lib/auth";

export default function HomePage() {
  const navigate = useNavigate();
  const user = getSessionUser();

  function handleLogout() {
    // Spec 0006 trará a invalidação do refresh token no backend.
    clearSession();
    navigate("/login", { replace: true });
  }

  return (
    <main className="container">
      <h1>DataPulse</h1>
      <p>
        Bem-vindo, <strong>{user?.email ?? "usuário"}</strong>!
      </p>
      <p className="status">
        Sessão iniciada com sucesso. O dashboard chega nas próximas specs.
      </p>
      <button className="secondary" onClick={handleLogout}>
        Sair
      </button>
    </main>
  );
}
