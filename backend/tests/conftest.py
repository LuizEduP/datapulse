"""Fixtures compartilhadas dos testes.

Usa um SQLite em memória com pool estático para isolar os testes do
`dev.db` local. `client` já vem logado como `user`; `anon_client` não.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.core.security import create_access_token
from app.database import Base, get_db
from app.main import app
from app.models import User

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def open_login(monkeypatch):
    """A lista de e-mails do `.env` local não interfere nos testes."""
    monkeypatch.setattr(settings, "allowed_emails", "")


def auth_header(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


def _create_user(session, email: str, sub: str, name: str) -> User:
    user = User(email=email, google_sub=sub, name=name)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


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
def anon_client(db_session):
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
    return _create_user(db_session, "ana@example.com", "google-ana", "Ana Souza")


@pytest.fixture()
def other_headers(db_session) -> dict[str, str]:
    """Cabeçalho de um segundo usuário, para testar permissões."""
    return auth_header(_create_user(db_session, "bruno@example.com", "google-bruno", "Bruno Lima"))


@pytest.fixture()
def client(anon_client, user):
    anon_client.headers.update(auth_header(user))
    return anon_client
