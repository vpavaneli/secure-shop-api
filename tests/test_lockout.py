from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import User
from app.services.auth import MAX_FAILED_ATTEMPTS

USUARIO = {
    "email": "ana@teste.com",
    "full_name": "Ana Lima",
    "password": "uma senha bem comprida",
}


def login(client, password):
    return client.post(
        "/v1/auth/login",
        data={"username": USUARIO["email"], "password": password},
    )


def errar_senha(client, vezes):
    for _ in range(vezes):
        login(client, "senha errada mesmo")


def test_conta_bloqueia_apos_tentativas_erradas(client):
    client.post("/v1/users", json=USUARIO)
    errar_senha(client, MAX_FAILED_ATTEMPTS)

    response = login(client, USUARIO["password"])

    assert response.status_code == 401


def test_conta_bloqueada_tem_mesma_mensagem(client):
    client.post("/v1/users", json=USUARIO)
    senha_errada = login(client, "senha errada mesmo")
    errar_senha(client, MAX_FAILED_ATTEMPTS)

    bloqueada = login(client, USUARIO["password"])

    assert bloqueada.json() == senha_errada.json()


def test_login_certo_zera_contador(client):
    client.post("/v1/users", json=USUARIO)
    errar_senha(client, MAX_FAILED_ATTEMPTS - 1)
    login(client, USUARIO["password"])
    errar_senha(client, MAX_FAILED_ATTEMPTS - 1)

    response = login(client, USUARIO["password"])

    assert response.status_code == 200


def test_conta_desbloqueia_depois_do_tempo(client, session):
    client.post("/v1/users", json=USUARIO)
    errar_senha(client, MAX_FAILED_ATTEMPTS)

    user = session.scalar(select(User).where(User.email == USUARIO["email"]))
    user.locked_until = datetime.now(timezone.utc) - timedelta(minutes=1)
    session.commit()

    response = login(client, USUARIO["password"])

    assert response.status_code == 200