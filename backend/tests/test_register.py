"""Testes da Spec 0005 — Tela de cadastro.

Critérios de aceite:
- `POST /auth/register` cria o usuário e associa o plano Free.
- E-mail duplicado retorna erro amigável (409).
- Senha mínima de 8 caracteres.
"""

from sqlalchemy import select

from app.core.security import verify_password
from app.models import User

REGISTER_URL = "/auth/register"
EMAIL_ALREADY_REGISTERED = "Este e-mail já está cadastrado. Faça login ou use outro e-mail."


class TestRegister:
    def test_cadastro_cria_usuario_no_plano_free(self, client, db_session):
        response = client.post(
            REGISTER_URL,
            json={"email": "nova@example.com", "password": "senha-segura"},
        )

        assert response.status_code == 201
        body = response.json()
        assert body["email"] == "nova@example.com"
        assert body["plan"] == "free"
        assert "password" not in body
        assert "hashed_password" not in body

        user = db_session.scalar(select(User).where(User.email == "nova@example.com"))
        assert user is not None
        assert user.plan == "free"

    def test_cadastro_armazena_senha_com_hash(self, client, db_session):
        response = client.post(
            REGISTER_URL,
            json={"email": "hash@example.com", "password": "senha-segura"},
        )

        assert response.status_code == 201
        user = db_session.scalar(select(User).where(User.email == "hash@example.com"))
        assert user.hashed_password != "senha-segura"
        assert verify_password("senha-segura", user.hashed_password)

    def test_email_duplicado_retorna_erro_amigavel(self, client, user):
        response = client.post(
            REGISTER_URL,
            json={"email": user.email, "password": "outra-senha"},
        )

        assert response.status_code == 409
        assert response.json()["detail"] == EMAIL_ALREADY_REGISTERED

    def test_email_duplicado_e_case_insensitive(self, client, user):
        response = client.post(
            REGISTER_URL,
            json={"email": user.email.upper(), "password": "outra-senha"},
        )

        assert response.status_code == 409
        assert response.json()["detail"] == EMAIL_ALREADY_REGISTERED

    def test_email_normalizado_para_minusculas(self, client, db_session):
        response = client.post(
            REGISTER_URL,
            json={"email": "Ana@Example.com", "password": "senha-segura"},
        )

        assert response.status_code == 201
        assert response.json()["email"] == "ana@example.com"
        assert (
            db_session.scalar(select(User).where(User.email == "ana@example.com"))
            is not None
        )

    def test_senha_menor_que_8_caracteres_retorna_422(self, client):
        response = client.post(
            REGISTER_URL,
            json={"email": "curta@example.com", "password": "1234567"},
        )

        assert response.status_code == 422

    def test_email_invalido_retorna_422(self, client):
        response = client.post(
            REGISTER_URL,
            json={"email": "nao-e-email", "password": "senha-segura"},
        )

        assert response.status_code == 422

    def test_usuario_registrado_consegue_logar(self, client):
        register = client.post(
            REGISTER_URL,
            json={"email": "login@example.com", "password": "senha-segura"},
        )
        assert register.status_code == 201

        login = client.post(
            "/auth/login",
            json={"email": "login@example.com", "password": "senha-segura"},
        )

        assert login.status_code == 200
        body = login.json()
        assert body["access_token"]
        assert body["user"]["email"] == "login@example.com"
        assert body["user"]["plan"] == "free"
