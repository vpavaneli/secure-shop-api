import pytest

PRODUTO = {
    "name": "Controle sem fio",
    "description": "Controle para console",
    "price": "199.90",
    "stock": 10,
}


@pytest.fixture
def staff(make_user):
    return make_user("manager")


@pytest.fixture
def categoria_id(client, staff):
    response = client.post("/v1/categories", json={"name": "Games"}, headers=staff)
    return response.json()["id"]


def criar_produto(client, headers, categoria_id, **mudancas):
    dados = {**PRODUTO, "category_id": categoria_id, **mudancas}
    return client.post("/v1/products", json=dados, headers=headers)


# ---------- leitura pública ----------


def test_lista_produtos_sem_login(client, staff, categoria_id):
    criar_produto(client, staff, categoria_id)

    response = client.get("/v1/products")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["name"] == PRODUTO["name"]
    assert data["items"][0]["price"] == "199.90"


def test_busca_produto_por_id_sem_login(client, staff, categoria_id):
    produto_id = criar_produto(client, staff, categoria_id).json()["id"]

    response = client.get(f"/v1/products/{produto_id}")

    assert response.status_code == 200


def test_produto_inexistente_retorna_404(client):
    response = client.get("/v1/products/999")

    assert response.status_code == 404


# ---------- paginação e filtros ----------


def test_page_size_acima_do_limite_retorna_422(client):
    response = client.get("/v1/products?page_size=101")

    assert response.status_code == 422


def test_paginacao(client, staff, categoria_id):
    for i in range(5):
        criar_produto(client, staff, categoria_id, name=f"Produto {i}")

    response = client.get("/v1/products?page=2&page_size=2")

    data = response.json()
    assert data["total"] == 5
    assert data["page"] == 2
    assert [p["name"] for p in data["items"]] == ["Produto 2", "Produto 3"]


def test_filtro_por_nome_ignora_maiusculas(client, staff, categoria_id):
    criar_produto(client, staff, categoria_id, name="Controle sem fio")
    criar_produto(client, staff, categoria_id, name="Headset gamer")

    response = client.get("/v1/products?search=CONTROLE")

    nomes = [p["name"] for p in response.json()["items"]]
    assert nomes == ["Controle sem fio"]


def test_filtro_por_faixa_de_preco(client, staff, categoria_id):
    criar_produto(client, staff, categoria_id, name="Barato", price="50.00")
    criar_produto(client, staff, categoria_id, name="Medio", price="150.00")
    criar_produto(client, staff, categoria_id, name="Caro", price="500.00")

    response = client.get("/v1/products?min_price=100&max_price=200")

    nomes = [p["name"] for p in response.json()["items"]]
    assert nomes == ["Medio"]


def test_filtro_por_categoria(client, staff, categoria_id):
    outra = client.post(
        "/v1/categories", json={"name": "Livros"}, headers=staff
    ).json()["id"]
    criar_produto(client, staff, categoria_id, name="Controle")
    criar_produto(client, staff, outra, name="Livro de Python")

    response = client.get(f"/v1/products?category_id={outra}")

    nomes = [p["name"] for p in response.json()["items"]]
    assert nomes == ["Livro de Python"]


# ---------- escrita: quem pode ----------


def test_gerente_cria_produto(client, staff, categoria_id):
    response = criar_produto(client, staff, categoria_id)

    assert response.status_code == 201


def test_admin_cria_produto(client, make_user, categoria_id):
    response = criar_produto(client, make_user("admin"), categoria_id)

    assert response.status_code == 201


def test_cliente_nao_cria_produto(client, make_user, categoria_id):
    response = criar_produto(client, make_user("customer"), categoria_id)

    assert response.status_code == 403


def test_sem_login_nao_cria_produto(client, categoria_id):
    response = criar_produto(client, {}, categoria_id)

    assert response.status_code == 401


def test_cliente_nao_edita_nem_remove_produto(client, staff, make_user, categoria_id):
    produto_id = criar_produto(client, staff, categoria_id).json()["id"]
    cliente = make_user("customer")

    editar = client.patch(
        f"/v1/products/{produto_id}", json={"price": "1.00"}, headers=cliente
    )
    remover = client.delete(f"/v1/products/{produto_id}", headers=cliente)

    assert editar.status_code == 403
    assert remover.status_code == 403
    assert client.get(f"/v1/products/{produto_id}").json()["price"] == "199.90"


def test_sem_login_nao_edita_nem_remove(client, staff, categoria_id):
    produto_id = criar_produto(client, staff, categoria_id).json()["id"]

    editar = client.patch(f"/v1/products/{produto_id}", json={"price": "1.00"})
    remover = client.delete(f"/v1/products/{produto_id}")

    assert editar.status_code == 401
    assert remover.status_code == 401


# ---------- edição e remoção ----------


def test_gerente_edita_so_o_campo_enviado(client, staff, categoria_id):
    produto_id = criar_produto(client, staff, categoria_id).json()["id"]

    response = client.patch(
        f"/v1/products/{produto_id}", json={"price": "149.90"}, headers=staff
    )

    assert response.status_code == 200
    assert response.json()["price"] == "149.90"
    assert response.json()["name"] == PRODUTO["name"]


def test_remover_desativa_e_some_da_listagem(client, staff, categoria_id):
    produto_id = criar_produto(client, staff, categoria_id).json()["id"]

    response = client.delete(f"/v1/products/{produto_id}", headers=staff)

    assert response.status_code == 204
    assert client.get(f"/v1/products/{produto_id}").status_code == 404
    assert client.get("/v1/products").json()["total"] == 0


# ---------- validação ----------


@pytest.mark.parametrize(
    "mudanca",
    [
        {"price": "0"},
        {"price": "-10.00"},
        {"price": "10.999"},
        {"stock": -1},
        {"name": "X"},
        {"is_active": False},
    ],
)
def test_dados_invalidos_retornam_422(client, staff, categoria_id, mudanca):
    response = criar_produto(client, staff, categoria_id, **mudanca)

    assert response.status_code == 422


def test_categoria_inexistente_retorna_404(client, staff):
    response = criar_produto(client, staff, 999)

    assert response.status_code == 404


def test_editar_com_campo_nulo_retorna_422(client, staff, categoria_id):
    produto_id = criar_produto(client, staff, categoria_id).json()["id"]

    response = client.patch(
        f"/v1/products/{produto_id}", json={"name": None}, headers=staff
    )

    assert response.status_code == 422


def test_busca_ignora_espacos_nas_pontas(client, staff, categoria_id):
    criar_produto(client, staff, categoria_id, name="Controle sem fio")

    response = client.get("/v1/products", params={"search": "  controle  "})

    assert response.json()["total"] == 1
