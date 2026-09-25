"""Rotas de autenticação.

Spec 0004 — Tela de login:
- `POST /auth/login` valida e-mail/senha e retorna um par de tokens JWT
  (access de 15 min + refresh de 7 dias).
- Credenciais inválidas retornam sempre o mesmo erro genérico, sem revelar
  se o e-mail existe ou a senha está errada.

Spec 0005 — Tela de cadastro:
- `POST /auth/register` cria o usuário (senha mínima de 8 caracteres) e o
  associa ao plano Free.
- E-mail duplicado retorna 409 com mensagem amigável.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.database import get_db
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])

# Mensagem única para qualquer falha de credencial (não enumerar usuários).
INVALID_CREDENTIALS = "E-mail ou senha inválidos."
EMAIL_ALREADY_REGISTERED = "Este e-mail já está cadastrado. Faça login ou use outro e-mail."


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Autentica o usuário e retorna tokens JWT",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Valida as credenciais e cria a sessão (access + refresh token)."""
    email = payload.email.lower()
    user = db.scalar(select(User).where(User.email == email))

    # Mesma resposta para usuário inexistente, senha errada ou usuário
    # desativado: não vazar informação sobre quais e-mails existem.
    if user is None or not user.is_active or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=INVALID_CREDENTIALS,
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id))

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cria um novo usuário no plano Free",
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> UserOut:
    """Cria o usuário com senha hasheada e plano Free.

    A senha mínima (8 caracteres) e o formato de e-mail são validados pelo
    schema `RegisterRequest` (422 em caso de violação).
    """
    email = payload.email.lower()

    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=EMAIL_ALREADY_REGISTERED,
        )

    user = User(email=email, hashed_password=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)

    return UserOut.model_validate(user)
