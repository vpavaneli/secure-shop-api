import pytest

from app.models import User
from app.scripts.set_role import set_role


def criar_usuario(session, email="maria@teste.com"):
    user = User(email=email, full_name="Maria", password_hash="x")
    session.add(user)
    session.commit()
    return user


def test_set_role_muda_perfil(session):
    criar_usuario(session)

    user = set_role(session, "MARIA@teste.com", "manager")

    assert user.role == "manager"


def test_set_role_recusa_perfil_invalido(session):
    criar_usuario(session)

    with pytest.raises(ValueError):
        set_role(session, "maria@teste.com", "superusuario")


def test_set_role_usuario_inexistente(session):
    with pytest.raises(LookupError):
        set_role(session, "ninguem@teste.com", "admin")
