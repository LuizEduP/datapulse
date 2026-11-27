"""Rotas de autenticação — Spec 0059: login somente com Google.

- `GET /auth/config` informa o ID do cliente OAuth ao frontend.
- `POST /auth/google` valida o ID token do Google, cria o usuário no primeiro
  acesso e devolve o access token da API.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.security import (
    GoogleUnavailable,
    InvalidGoogleToken,
    create_access_token,
    verify_google_token,
)
from app.database import get_db
from app.models import User
from app.schemas.auth import AuthConfig, GoogleLoginRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])

NOT_CONFIGURED = "Login com Google não configurado: defina GOOGLE_CLIENT_ID em backend/.env."
LOGIN_FAILED = "Não foi possível validar o login com o Google. Tente novamente."
GOOGLE_OFFLINE = "Não foi possível falar com o Google agora. Tente novamente em instantes."
EMAIL_IN_USE = "Este e-mail já está ligado a outra conta Google."
NOT_ALLOWED = "Este e-mail não está autorizado a entrar neste site."


@router.get("/config", response_model=AuthConfig, summary="Configuração pública do login")
def auth_config() -> AuthConfig:
    return AuthConfig(google_client_id=settings.google_client_id)


@router.post("/google", response_model=TokenResponse, summary="Entra com a conta Google")
def google_login(payload: GoogleLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    if not settings.google_client_id:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=NOT_CONFIGURED)

    try:
        claims = verify_google_token(payload.credential)
    except GoogleUnavailable:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=GOOGLE_OFFLINE) from None
    except InvalidGoogleToken:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=LOGIN_FAILED) from None

    sub = claims["sub"]
    email = claims["email"].lower()
    if not settings.is_email_allowed(email):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail=NOT_ALLOWED)

    user = db.scalar(select(User).where(User.google_sub == sub))
    if user is None:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email)
            db.add(user)
        elif user.google_sub is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, detail=EMAIL_IN_USE)
        # Conta nova ou conta antiga (e-mail/senha) com o mesmo e-mail verificado.
        user.google_sub = sub

    if user.is_active is False:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=LOGIN_FAILED)

    # Nome e foto são públicos nas telas; o e-mail nunca é exibido a terceiros.
    user.name = (claims.get("name") or "Usuário")[:255]
    user.picture = claims.get("picture")
    db.commit()
    db.refresh(user)

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )
