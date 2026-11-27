"""Dependências compartilhadas pelas rotas protegidas."""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.core.security import decode_access_token
from app.database import get_db
from app.models import User

SESSION_INVALID = "Sessão expirada ou inválida. Entre novamente."

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Usuário autenticado pelo cabeçalho `Authorization: Bearer <token>`."""
    error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=SESSION_INVALID,
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise error
    try:
        user_id = decode_access_token(credentials.credentials)
    except (jwt.PyJWTError, ValueError):
        raise error from None

    user = db.get(User, user_id)
    # Quem sai da lista de e-mails perde o acesso mesmo com a sessão aberta.
    if user is None or not user.is_active or not settings.is_email_allowed(user.email):
        raise error
    return user
