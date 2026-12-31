import pytest

URL_VALIDA = "https://cdn.secureshop.com/produtos/controle.jpg"


@pytest.fixture
def staff(make_user):
    return make_user("manager")


@pytest.fixture
def categoria_id(client, staff):
    response = client.post("/v1/categories", json={"name": "Games"}, headers=staff)
    return response.json()["id"]


def criar_produto(client, headers, categoria_id, **mudancas):
    dados = {
        "name": "Controle sem fio",
        "price": "199.90",
        "stock": 10,
        "category_id": categoria_id,
        **mudancas,
    }
    return client.post("/v1/products", json=dados, headers=headers)


def test_url_de_dominio_permitido_e_aceita(client, staff, categoria_id):
    response = criar_produto(client, staff, categoria_id, image_url=URL_VALIDA)

    assert response.status_code == 201
    assert response.json()["image_url"] == URL_VALIDA


def test_os_dois_dominios_permitidos_funcionam(client, staff, categoria_id):
    response = criar_produto(
        client,
        staff,
        categoria_id,
        image_url="https://images.secureshop.com/controle.png",
    )

    assert response.status_code == 201


def test_produto_sem_imagem_e_aceito(client, staff, categoria_id):
    response = criar_produto(client, staff, categoria_id)

    assert response.status_code == 201
    assert response.json()["image_url"] is None


@pytest.mark.parametrize(
    "url_perigosa",
    [
        "http://cdn.secureshop.com/controle.jpg",
        "https://site-do-atacante.com/foto.jpg",
        "https://localhost/foto.jpg",
        "http://localhost:5432",
        "https://127.0.0.1/foto.jpg",
        "http://169.254.169.254/latest/meta-data/",
        "https://cdn.secureshop.com.site-do-atacante.com/foto.jpg",
        "https://cdn.secureshop.com@site-do-atacante.com/foto.jpg",
        "https://cdn.secureshop.com:8080/foto.jpg",
        "ftp://cdn.secureshop.com/foto.jpg",
        "file:///etc/passwd",
        "isso nem e uma url",
        "https://cdn.secureshop.com/" + "a" * 500,
    ],
)
def test_url_perigosa_e_recusada(client, staff, categoria_id, url_perigosa):
    response = criar_produto(client, staff, categoria_id, image_url=url_perigosa)

    assert response.status_code == 422


def test_editar_imagem_tambem_e_validado(client, staff, categoria_id):
    produto_id = criar_produto(client, staff, categoria_id).json()["id"]

    perigosa = client.patch(
        f"/v1/products/{produto_id}",
        json={"image_url": "http://169.254.169.254/latest/meta-data/"},
        headers=staff,
    )
    valida = client.patch(
        f"/v1/products/{produto_id}", json={"image_url": URL_VALIDA}, headers=staff
    )

    assert perigosa.status_code == 422
    assert valida.status_code == 200
    assert valida.json()["image_url"] == URL_VALIDA


def test_remover_imagem_com_null(client, staff, categoria_id):
    produto_id = criar_produto(client, staff, categoria_id, image_url=URL_VALIDA).json()[
        "id"
    ]

    response = client.patch(
        f"/v1/products/{produto_id}", json={"image_url": None}, headers=staff
    )

    assert response.status_code == 200
    assert response.json()["image_url"] is None
