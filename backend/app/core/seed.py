"""Seed do usuário de demonstração para apresentação local.

Enquanto o cadastro (Spec 0005) não existe, criamos um usuário demo no
primeiro start da API. Em produção este comportamento deve ser removido
(ou protegido por configuração).
"""

import logging

from sqlalchemy import select

from app.config import settings
from app.core.security import hash_password
from app.database import SessionLocal
from app.models import User

logger = logging.getLogger(__name__)


def seed_demo_user() -> None:
    """Cria o usuário demo se a tabela `users` estiver vazia.

    Não interrompe o start da API em caso de erro (ex.: migrações ainda
    não aplicadas); apenas registra um aviso no log.
    """
    db = SessionLocal()
    try:
        existing = db.scalar(select(User).where(User.email == settings.demo_user_email))
        if existing is not None:
            return

        db.add(
            User(
                email=settings.demo_user_email,
                hashed_password=hash_password(settings.demo_user_password),
            )
        )
        db.commit()
        logger.info(
            "Usuário demo criado: %s (senha em DEMO_USER_PASSWORD)",
            settings.demo_user_email,
        )
    except Exception:
        db.rollback()
        logger.warning(
            "Não foi possível criar o usuário demo. Rode `alembic upgrade head` "
            "antes de subir a API.",
            exc_info=True,
        )
    finally:
        db.close()
