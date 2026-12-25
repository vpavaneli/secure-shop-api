from datetime import datetime, timedelta, timezone

import jwt

from app.settings import settings

USUARIO = {
    "email": "joao@teste.com",
    "full_name": "Joao Souza",
    "password": "uma senha bem comprida",
}


def cadastrar_e_logar(client):
    client.post("/v1/users", json=USUARIO)
    response = client.post(
        "/v1/auth/login",
        data={"username": USUARIO["email"], "password": USUARIO["password"]},
    )
    return response


def test_login_correto_retorna_token(client):
    response = cadastrar_e_logar(client)

    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]


def test_login_senha_errada_retorna_401(client):
    client.post("/v1/users", json=USUARIO)
    response = client.post(
        "/v1/auth/login",
        data={"username": USUARIO["email"], "password": "senha errada mesmo"},
    )

    assert response.status_code == 401


def test_email_inexistente_tem_mesma_mensagem(client):
    client.post("/v1/users", json=USUARIO)
    senha_errada = client.post(
        "/v1/auth/login",
        data={"username": USUARIO["email"], "password": "senha errada mesmo"},
    )
    email_inexistente = client.post(
        "/v1/auth/login",
        data={"username": "ninguem@teste.com", "password": "qualquer coisa"},
    )

    assert email_inexistente.status_code == 401
    assert email_inexistente.json() == senha_errada.json()


def test_me_sem_token_retorna_401(client):
    response = client.get("/v1/users/me")

    assert response.status_code == 401


def test_me_com_token_retorna_usuario(client):
    token = cadastrar_e_logar(client).json()["access_token"]
    response = client.get(
        "/v1/users/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["email"] == USUARIO["email"]


def test_token_adulterado_retorna_401(client):
    token = cadastrar_e_logar(client).json()["access_token"]
    response = client.get(
        "/v1/users/me", headers={"Authorization": f"Bearer {token}x"}
    )

    assert response.status_code == 401


def test_token_expirado_retorna_401(client):
    cadastrar_e_logar(client)
    agora = datetime.now(timezone.utc)
    token_expirado = jwt.encode(
        {"sub": "1", "iat": agora - timedelta(hours=2), "exp": agora - timedelta(hours=1)},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    response = client.get(
        "/v1/users/me", headers={"Authorization": f"Bearer {token_expirado}"}
    )

    assert response.status_code == 401


def test_token_com_outra_chave_retorna_401(client):
    cadastrar_e_logar(client)
    agora = datetime.now(timezone.utc)
    token_falso = jwt.encode(
        {"sub": "1", "iat": agora, "exp": agora + timedelta(minutes=5)},
        "uma-chave-que-o-atacante-inventou-123456",
        algorithm="HS256",
    )
    response = client.get(
        "/v1/users/me", headers={"Authorization": f"Bearer {token_falso}"}
    )

    assert response.status_code == 401