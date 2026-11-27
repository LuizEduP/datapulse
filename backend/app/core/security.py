"""Segurança: validação do login Google e sessão JWT da API (Spec 0059).

Fluxo: o navegador recebe do Google um *ID token*; a API confere assinatura,
destinatário (`aud`), emissor (`iss`) e validade, e então emite o seu próprio
access token, exigido nas demais rotas.
"""

from datetime import datetime, timedelta, timezone

import jwt
from jwt import PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError

from app.config import settings

GOOGLE_CERTS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")

# Guarda as chaves públicas do Google em cache entre requisições.
_google_keys = PyJWKClient(GOOGLE_CERTS_URL)


class InvalidGoogleToken(ValueError):
    """O ID token não passou na verificação."""


class GoogleUnavailable(RuntimeError):
    """Não foi possível baixar as chaves públicas do Google."""


def verify_google_token(credential: str) -> dict:
    """Valida o ID token do Google e devolve os dados (claims) do usuário."""
    try:
        key = _google_keys.get_signing_key_from_jwt(credential).key
        claims = jwt.decode(
            credential,
            key,
            algorithms=["RS256"],
            audience=settings.google_client_id,
            options={"require": ["exp", "iat", "aud", "iss", "sub"]},
            leeway=10,
        )
    except PyJWKClientConnectionError as exc:
        raise GoogleUnavailable() from exc
    except jwt.PyJWTError as exc:
        raise InvalidGoogleToken() from exc

    if claims["iss"] not in GOOGLE_ISSUERS:
        raise InvalidGoogleToken()
    if not claims.get("email") or claims.get("email_verified") not in (True, "true"):
        raise InvalidGoogleToken()
    return claims


def create_access_token(subject: str) -> str:
    """Emite o access token JWT da API para o usuário `subject`."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int:
    """Devolve o id do usuário de um access token válido (senão, levanta erro)."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["exp", "sub"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("tipo de token inválido")
    return int(payload["sub"])
