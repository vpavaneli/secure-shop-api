from sqlalchemy import select

from app.models import User

USUARIO_VALIDO = {
    "email": "maria@teste.com",
    "full_name": "Maria Silva",
    "password": "uma senha bem comprida",
}


def test_cadastro_retorna_201_sem_senha(client):
    response = client.post("/v1/users", json=USUARIO_VALIDO)

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "maria@teste.com"
    assert data["role"] == "customer"
    assert "password" not in data
    assert "password_hash" not in data


def test_senha_salva_com_hash_argon2(client, session):
    client.post("/v1/users", json=USUARIO_VALIDO)

    user = session.scalar(select(User).where(User.email == "maria@teste.com"))
    assert user.password_hash.startswith("$argon2")
    assert user.password_hash != USUARIO_VALIDO["password"]


def test_email_duplicado_retorna_409(client):
    client.post("/v1/users", json=USUARIO_VALIDO)
    response = client.post("/v1/users", json=USUARIO_VALIDO)

    assert response.status_code == 409


def test_email_com_maiuscula_conta_como_duplicado(client):
    client.post("/v1/users", json=USUARIO_VALIDO)
    response = client.post(
        "/v1/users", json={**USUARIO_VALIDO, "email": "MARIA@teste.com"}
    )

    assert response.status_code == 409


def test_senha_curta_retorna_422(client):
    response = client.post(
        "/v1/users", json={**USUARIO_VALIDO, "password": "123456"}
    )

    assert response.status_code == 422


def test_nao_permite_escolher_role(client):
    response = client.post("/v1/users", json={**USUARIO_VALIDO, "role": "admin"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "extra_forbidden"


def test_email_invalido_retorna_422(client):
    response = client.post(
        "/v1/users", json={**USUARIO_VALIDO, "email": "isso-nao-e-email"}
    )

    assert response.status_code == 422