def test_lista_categorias_sem_login(client):
    response = client.get("/v1/categories")

    assert response.status_code == 200
    assert response.json() == []


def test_gerente_cria_categoria(client, make_user):
    response = client.post(
        "/v1/categories", json={"name": "Games"}, headers=make_user("manager")
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Games"


def test_cliente_nao_cria_categoria(client, make_user):
    response = client.post(
        "/v1/categories", json={"name": "Games"}, headers=make_user("customer")
    )

    assert response.status_code == 403


def test_sem_login_nao_cria_categoria(client):
    response = client.post("/v1/categories", json={"name": "Games"})

    assert response.status_code == 401


def test_categoria_repetida_retorna_409(client, make_user):
    headers = make_user("admin")
    client.post("/v1/categories", json={"name": "Games"}, headers=headers)
    response = client.post("/v1/categories", json={"name": "games"}, headers=headers)

    assert response.status_code == 409
