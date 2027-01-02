import pytest


@pytest.fixture
def staff(make_user):
    return make_user("manager")


@pytest.fixture
def cliente(make_user):
    return make_user("customer")


@pytest.fixture
def criar_produto(client, staff):
    categoria_id = client.post(
        "/v1/categories", json={"name": "Games"}, headers=staff
    ).json()["id"]

    def _criar(name="Controle sem fio", price="100.00", stock=10):
        return client.post(
            "/v1/products",
            json={
                "name": name,
                "price": price,
                "stock": stock,
                "category_id": categoria_id,
            },
            headers=staff,
        ).json()["id"]

    return _criar


def adicionar(client, headers, product_id, quantity=1):
    return client.post(
        "/v1/cart/items",
        json={"product_id": product_id, "quantity": quantity},
        headers=headers,
    )


# ---------- o que deve funcionar ----------


def test_carrinho_comeca_vazio(client, cliente):
    response = client.get("/v1/cart", headers=cliente)

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": "0.00"}


def test_adicionar_produto(client, cliente, criar_produto):
    produto_id = criar_produto()

    response = adicionar(client, cliente, produto_id, 2)

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["product_id"] == produto_id
    assert item["quantity"] == 2
    assert item["unit_price"] == "100.00"
    assert item["subtotal"] == "200.00"


def test_adicionar_o_mesmo_produto_soma_a_quantidade(client, cliente, criar_produto):
    produto_id = criar_produto()
    adicionar(client, cliente, produto_id, 2)

    response = adicionar(client, cliente, produto_id, 3)

    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["quantity"] == 5


def test_total_do_carrinho(client, cliente, criar_produto):
    controle = criar_produto(name="Controle", price="199.90")
    headset = criar_produto(name="Headset", price="50.05")
    adicionar(client, cliente, controle, 2)
    adicionar(client, cliente, headset, 1)

    response = client.get("/v1/cart", headers=cliente)

    assert response.json()["total"] == "449.85"


def test_alterar_quantidade(client, cliente, criar_produto):
    produto_id = criar_produto()
    adicionar(client, cliente, produto_id, 1)

    response = client.patch(
        f"/v1/cart/items/{produto_id}", json={"quantity": 4}, headers=cliente
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["quantity"] == 4


def test_remover_item(client, cliente, criar_produto):
    produto_id = criar_produto()
    adicionar(client, cliente, produto_id)

    response = client.delete(f"/v1/cart/items/{produto_id}", headers=cliente)

    assert response.status_code == 204
    assert client.get("/v1/cart", headers=cliente).json()["items"] == []


def test_esvaziar_carrinho(client, cliente, criar_produto):
    adicionar(client, cliente, criar_produto(name="Um"))
    adicionar(client, cliente, criar_produto(name="Dois"))

    response = client.delete("/v1/cart", headers=cliente)

    assert response.status_code == 204
    assert client.get("/v1/cart", headers=cliente).json()["items"] == []


def test_preco_vem_sempre_do_banco(client, cliente, staff, criar_produto):
    produto_id = criar_produto(price="100.00")
    adicionar(client, cliente, produto_id)

    client.patch(
        f"/v1/products/{produto_id}", json={"price": "80.00"}, headers=staff
    )

    item = client.get("/v1/cart", headers=cliente).json()["items"][0]
    assert item["unit_price"] == "80.00"


def test_produto_desativado_some_do_carrinho(client, cliente, staff, criar_produto):
    produto_id = criar_produto()
    adicionar(client, cliente, produto_id)

    client.delete(f"/v1/products/{produto_id}", headers=staff)

    response = client.get("/v1/cart", headers=cliente)
    assert response.json() == {"items": [], "total": "0.00"}


# ---------- o que deve ser recusado ----------


def test_sem_login_retorna_401(client):
    assert client.get("/v1/cart").status_code == 401
    assert client.post("/v1/cart/items", json={"product_id": 1}).status_code == 401
    assert client.delete("/v1/cart").status_code == 401


def test_produto_inexistente_retorna_404(client, cliente):
    response = adicionar(client, cliente, 999)

    assert response.status_code == 404


def test_produto_inativo_retorna_404(client, cliente, staff, criar_produto):
    produto_id = criar_produto()
    client.delete(f"/v1/products/{produto_id}", headers=staff)

    response = adicionar(client, cliente, produto_id)

    assert response.status_code == 404


@pytest.mark.parametrize("quantidade", [0, -1, 21])
def test_quantidade_fora_do_limite_retorna_422(
    client, cliente, criar_produto, quantidade
):
    response = adicionar(client, cliente, criar_produto(stock=100), quantidade)

    assert response.status_code == 422


def test_acima_do_estoque_retorna_409(client, cliente, criar_produto):
    response = adicionar(client, cliente, criar_produto(stock=3), 4)

    assert response.status_code == 409


def test_soma_acima_do_estoque_retorna_409(client, cliente, criar_produto):
    produto_id = criar_produto(stock=5)
    adicionar(client, cliente, produto_id, 3)

    response = adicionar(client, cliente, produto_id, 3)

    assert response.status_code == 409


def test_soma_acima_do_limite_de_20_retorna_409(client, cliente, criar_produto):
    produto_id = criar_produto(stock=100)
    adicionar(client, cliente, produto_id, 15)

    response = adicionar(client, cliente, produto_id, 10)

    assert response.status_code == 409


def test_alterar_para_acima_do_estoque_retorna_409(client, cliente, criar_produto):
    produto_id = criar_produto(stock=5)
    adicionar(client, cliente, produto_id, 1)

    response = client.patch(
        f"/v1/cart/items/{produto_id}", json={"quantity": 6}, headers=cliente
    )

    assert response.status_code == 409


def test_nao_aceita_preco_enviado_pelo_cliente(client, cliente, criar_produto):
    response = client.post(
        "/v1/cart/items",
        json={"product_id": criar_produto(), "quantity": 1, "price": "0.01"},
        headers=cliente,
    )

    assert response.status_code == 422


def test_item_fora_do_carrinho_retorna_404(client, cliente, criar_produto):
    produto_id = criar_produto()

    editar = client.patch(
        f"/v1/cart/items/{produto_id}", json={"quantity": 2}, headers=cliente
    )
    remover = client.delete(f"/v1/cart/items/{produto_id}", headers=cliente)

    assert editar.status_code == 404
    assert remover.status_code == 404


# ---------- BOLA: um cliente não mexe no carrinho do outro ----------


def test_cada_usuario_ve_so_o_proprio_carrinho(client, make_user, criar_produto):
    ana = make_user("customer")
    bruno = make_user("customer")
    adicionar(client, ana, criar_produto(name="Item da Ana"))

    carrinho_do_bruno = client.get("/v1/cart", headers=bruno).json()

    assert carrinho_do_bruno["items"] == []


def test_usuario_nao_altera_nem_remove_item_de_outro(client, make_user, criar_produto):
    ana = make_user("customer")
    bruno = make_user("customer")
    produto_id = criar_produto()
    adicionar(client, ana, produto_id, 2)

    editar = client.patch(
        f"/v1/cart/items/{produto_id}", json={"quantity": 9}, headers=bruno
    )
    remover = client.delete(f"/v1/cart/items/{produto_id}", headers=bruno)
    esvaziar = client.delete("/v1/cart", headers=bruno)

    assert editar.status_code == 404
    assert remover.status_code == 404
    assert esvaziar.status_code == 204
    item_da_ana = client.get("/v1/cart", headers=ana).json()["items"][0]
    assert item_da_ana["quantity"] == 2


def test_rotas_nao_aceitam_id_de_usuario(client, cliente):
    response = client.get("/v1/users/1/cart", headers=cliente)

    assert response.status_code == 404


def test_nao_aceita_user_id_no_corpo(client, make_user, criar_produto):
    ana = make_user("customer")

    response = client.post(
        "/v1/cart/items",
        json={"product_id": criar_produto(), "quantity": 1, "user_id": 999},
        headers=ana,
    )

    assert response.status_code == 422
