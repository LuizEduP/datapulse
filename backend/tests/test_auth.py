"""Testes da Spec 0004 — Tela de login.

Critérios de aceite:
- Credencial válida cria sessão (retorna access + refresh).
- Credencial inválida retorna erro genérico (mesmo para e-mail inexistente).
- Access token expira em 15 min; refresh token expira em 7 dias.
"""

from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings
from app.core.security import create_access_token, create_refresh_token
from app.models import User

LOGIN_URL = "/auth/login"
INVALID_CREDENTIALS = "E-mail ou senha inválidos."


class TestLogin:
    def test_credenciais_validas_criam_sessao(self, client, user):
        response = client.post(
            LOGIN_URL,
            json={"email": "ana@example.com", "password": "senha-forte"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["token_type"] == "bearer"
        assert body["access_token"]
        assert body["refresh_token"]
        assert body["expires_in"] == settings.access_token_expire_minutes * 60
        assert body["user"]["email"] == "ana@example.com"

    def test_email_case_insensitive(self, client, user):
        response = client.post(
            LOGIN_URL,
            json={"email": "ANA@Example.com", "password": "senha-forte"},
        )

        assert response.status_code == 200
        assert response.json()["user"]["email"] == "ana@example.com"

    def test_senha_invalida_retorna_erro_generico(self, client, user):
        response = client.post(
            LOGIN_URL,
            json={"email": "ana@example.com", "password": "senha-errada"},
        )

        assert response.status_code == 401
        assert response.json()["detail"] == INVALID_CREDENTIALS

    def test_email_inexistente_retorna_mesmo_erro_generico(self, client, user):
        """Não pode vazar se o e-mail existe ou não (anti-enumeração)."""
        response = client.post(
            LOGIN_URL,
            json={"email": "nao-existe@example.com", "password": "senha-forte"},
        )

        assert response.status_code == 401
        assert response.json()["detail"] == INVALID_CREDENTIALS

    def test_email_invalido_e_rejeitado_pela_validacao(self, client):
        response = client.post(
            LOGIN_URL,
            json={"email": "nao-e-email", "password": "senha-forte"},
        )

        assert response.status_code == 422

    def test_usuario_desativado_nao_loga(self, client, db_session, user):
        db_user = db_session.get(User, user.id)
        db_user.is_active = False
        db_session.commit()

        response = client.post(
            LOGIN_URL,
            json={"email": "ana@example.com", "password": "senha-forte"},
        )

        assert response.status_code == 401
        assert response.json()["detail"] == INVALID_CREDENTIALS


class TestTokens:
    def test_access_token_expira_em_15_minutos(self):
        token = create_access_token("42")
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )

        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        issued_at = datetime.fromtimestamp(payload["iat"], tz=timezone.utc)

        assert payload["type"] == "access"
        assert expires_at - issued_at == timedelta(
            minutes=settings.access_token_expire_minutes
        )

    def test_refresh_token_expira_em_7_dias(self):
        token = create_refresh_token("42")
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )

        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        issued_at = datetime.fromtimestamp(payload["iat"], tz=timezone.utc)

        assert payload["type"] == "refresh"
        assert expires_at - issued_at == timedelta(days=settings.refresh_token_expire_days)

    def test_access_token_contem_subject_do_usuario(self):
        token = create_access_token("7")
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )

        assert payload["sub"] == "7"


class TestSecurity:
    def test_hash_e_verificacao_de_senha(self):
        from app.core.security import hash_password, verify_password

        hashed = hash_password("minha-senha")
        assert hashed != "minha-senha"
        assert verify_password("minha-senha", hashed)
        assert not verify_password("senha-errada", hashed)

    def test_hash_e_salgado(self):
        from app.core.security import hash_password

        assert hash_password("mesma-senha") != hash_password("mesma-senha")
