"""Fixtures compartilhadas dos testes.

Usa um SQLite em memória com pool estático para isolar os testes do
`dev.db` local. O `TestClient` é instanciado sem gerenciador de contexto
de propósito: assim o lifespan da aplicação (que cria o usuário demo no
banco real) não é executado nos testes.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.database import Base, get_db
from app.main import app
from app.models import User

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


@pytest.fixture()
def user(db_session) -> User:
    """Cria um usuário de teste com senha conhecida."""
    user = User(
        email="ana@example.com",
        hashed_password=hash_password("senha-forte"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user
