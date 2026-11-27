"""Testes da Spec 0059 — login com Google e rotas protegidas."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.config import settings
from app.core import security
from app.core.security import (
    GoogleUnavailable,
    InvalidGoogleToken,
    create_access_token,
    decode_access_token,
)
from app.models import User

LOGIN_URL = "/auth/google"
CLIENT_ID = "teste.apps.googleusercontent.com"
CLAIMS = {
    "sub": "google-123",
    "email": "Carla@Example.com",
    "email_verified": True,
    "name": "Carla Dias",
    "picture": "https://example.com/foto.png",
}


@pytest.fixture(autouse=True)
def configured_client_id(monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", CLIENT_ID)


def _google_returns(monkeypatch, claims=None, error=None):
    def fake(_credential):
        if error:
            raise error
        return dict(claims)

    monkeypatch.setattr("app.routers.auth.verify_google_token", fake)


class TestGoogleLogin:
    def test_config_informa_o_client_id(self, anon_client):
        assert anon_client.get("/auth/config").json() == {"google_client_id": CLIENT_ID}

    def test_primeiro_acesso_cria_usuario_e_sessao(self, anon_client, db_session, monkeypatch):
        _google_returns(monkeypatch, CLAIMS)

        response = anon_client.post(LOGIN_URL, json={"credential": "token"})

        assert response.status_code == 200
        body = response.json()
        assert body["user"]["email"] == "carla@example.com"
        assert body["user"]["name"] == "Carla Dias"
        token = body["access_token"]
        listed = anon_client.get("/datasets", headers={"Authorization": f"Bearer {token}"})
        assert listed.status_code == 200

    def test_segundo_acesso_reutiliza_o_usuario(self, anon_client, db_session, monkeypatch):
        _google_returns(monkeypatch, CLAIMS)

        first = anon_client.post(LOGIN_URL, json={"credential": "token"}).json()
        second = anon_client.post(LOGIN_URL, json={"credential": "token"}).json()

        assert first["user"]["id"] == second["user"]["id"]
        assert db_session.query(User).count() == 1

    def test_conta_antiga_com_mesmo_email_e_vinculada(self, anon_client, db_session, monkeypatch):
        old = User(email="carla@example.com")
        db_session.add(old)
        db_session.commit()
        _google_returns(monkeypatch, CLAIMS)

        body = anon_client.post(LOGIN_URL, json={"credential": "token"}).json()

        assert body["user"]["id"] == old.id

    def test_email_ligado_a_outra_conta_google(self, anon_client, monkeypatch):
        _google_returns(monkeypatch, CLAIMS)
        anon_client.post(LOGIN_URL, json={"credential": "token"})
        _google_returns(monkeypatch, {**CLAIMS, "sub": "outra-conta"})

        assert anon_client.post(LOGIN_URL, json={"credential": "token"}).status_code == 409

    def test_usuario_desativado_nao_entra(self, anon_client, db_session, monkeypatch):
        db_session.add(User(email="carla@example.com", google_sub="google-123", is_active=False))
        db_session.commit()
        _google_returns(monkeypatch, CLAIMS)

        assert anon_client.post(LOGIN_URL, json={"credential": "token"}).status_code == 401

    def test_token_google_invalido(self, anon_client, monkeypatch):
        _google_returns(monkeypatch, error=InvalidGoogleToken())
        assert anon_client.post(LOGIN_URL, json={"credential": "x"}).status_code == 401

    def test_google_indisponivel(self, anon_client, monkeypatch):
        _google_returns(monkeypatch, error=GoogleUnavailable())
        assert anon_client.post(LOGIN_URL, json={"credential": "x"}).status_code == 503

    def test_sem_client_id_configurado(self, anon_client, monkeypatch):
        monkeypatch.setattr(settings, "google_client_id", "")
        assert anon_client.post(LOGIN_URL, json={"credential": "x"}).status_code == 503


class TestVerificacaoDoIdToken:
    """`verify_google_token` com uma chave RSA local no lugar da chave do Google."""

    @pytest.fixture()
    def sign(self, monkeypatch):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        monkeypatch.setattr(
            security._google_keys,
            "get_signing_key_from_jwt",
            lambda _token: SimpleNamespace(key=key.public_key()),
        )

        def make(**changes):
            now = datetime.now(timezone.utc)
            payload = {
                **CLAIMS,
                "iss": "https://accounts.google.com",
                "aud": CLIENT_ID,
                "iat": now,
                "exp": now + timedelta(minutes=5),
                **changes,
            }
            return jwt.encode(payload, key, algorithm="RS256")

        return make

    def test_token_valido(self, sign):
        assert security.verify_google_token(sign())["sub"] == "google-123"

    @pytest.mark.parametrize(
        "changes",
        [
            {"aud": "outro-app"},
            {"iss": "https://impostor.example.com"},
            {"exp": datetime(2000, 1, 1, tzinfo=timezone.utc)},
            {"email_verified": False},
        ],
    )
    def test_token_rejeitado(self, sign, changes):
        with pytest.raises(InvalidGoogleToken):
            security.verify_google_token(sign(**changes))

    def test_token_malformado(self):
        with pytest.raises(InvalidGoogleToken):
            security.verify_google_token("nao-e-um-jwt")


class TestRotasProtegidas:
    @pytest.mark.parametrize(
        "method,url",
        [
            ("get", "/datasets"),
            ("post", "/datasets/iris"),
            ("get", "/datasets/1"),
            ("delete", "/datasets/1"),
            ("get", "/datasets/1/analysis"),
            ("get", "/datasets/1/comments"),
            ("get", "/datasets/1/presets"),
            ("get", "/analysis/iris"),
        ],
    )
    def test_sem_token_retorna_401(self, anon_client, method, url):
        assert getattr(anon_client, method)(url).status_code == 401

    def test_token_adulterado_retorna_401(self, anon_client, user):
        token = create_access_token(str(user.id)) + "x"
        response = anon_client.get("/datasets", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401

    def test_token_carrega_o_id_do_usuario(self):
        assert decode_access_token(create_access_token("7")) == 7

    def test_token_de_outro_tipo_e_rejeitado(self):
        token = jwt.encode(
            {"sub": "1", "type": "refresh", "exp": datetime.now(timezone.utc) + timedelta(days=1)},
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )
        with pytest.raises(jwt.InvalidTokenError):
            decode_access_token(token)
