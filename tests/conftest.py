import os

os.environ.setdefault("POSTGRES_USER", "teste")
os.environ.setdefault("POSTGRES_PASSWORD", "teste")
os.environ.setdefault("POSTGRES_DB", "teste")
os.environ.setdefault("JWT_SECRET_KEY", "chave-de-teste-com-pelo-menos-32-caracteres")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_session
from app.main import app


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(engine)


@pytest.fixture
def client(session):
    def get_session_override():
        yield session

    app.dependency_overrides[get_session] = get_session_override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()

@pytest.fixture
def make_user(client, session):
    """Cria um usuário com o perfil pedido e devolve os cabeçalhos com o token."""
    from app.scripts.set_role import set_role

    contador = {"n": 0}

    def _make_user(role: str = "customer") -> dict:
        contador["n"] += 1
        email = f"{role}{contador['n']}@teste.com"
        password = "uma senha bem comprida"
        client.post(
            "/v1/users",
            json={"email": email, "full_name": "Usuario Teste", "password": password},
        )
        set_role(session, email, role)
        token = client.post(
            "/v1/auth/login", data={"username": email, "password": password}
        ).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _make_user
