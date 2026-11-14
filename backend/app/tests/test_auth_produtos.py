def test_registrar_e_login(client):
    resp = client.post("/auth/registrar", json={
        "nome": "Maria", "email": "maria@teste.com", "senha": "senha123",
    })
    assert resp.status_code == 201
    assert resp.json()["email"] == "maria@teste.com"

    resp_login = client.post("/auth/login", json={"email": "maria@teste.com", "senha": "senha123"})
    assert resp_login.status_code == 200
    assert "access_token" in resp_login.json()


def test_login_senha_invalida(client):
    client.post("/auth/registrar", json={
        "nome": "Maria", "email": "maria2@teste.com", "senha": "senha123",
    })
    resp = client.post("/auth/login", json={"email": "maria2@teste.com", "senha": "errada"})
    assert resp.status_code == 401


def test_criar_produto_requer_autenticacao(client):
    resp = client.post("/produtos", json={
        "sku": "TESTE-1", "nome": "Produto Teste",
        "preco_compra": 10, "preco_venda": 15,
    })
    assert resp.status_code == 401


def test_criar_e_listar_produto(client, usuario_admin_token):
    headers = {"Authorization": f"Bearer {usuario_admin_token}"}
    resp = client.post("/produtos", json={
        "sku": "TESTE-1", "nome": "Produto Teste",
        "preco_compra": 10, "preco_venda": 15,
        "estoque_atual": 50, "estoque_minimo": 5, "estoque_maximo": 100,
    }, headers=headers)
    assert resp.status_code == 201
    assert resp.json()["sku"] == "TESTE-1"

    resp_dup = client.post("/produtos", json={
        "sku": "TESTE-1", "nome": "Duplicado",
        "preco_compra": 10, "preco_venda": 15,
    }, headers=headers)
    assert resp_dup.status_code == 400  # SKU duplicado deve ser rejeitado

    resp_list = client.get("/produtos", headers=headers)
    assert resp_list.status_code == 200
    assert len(resp_list.json()) == 1


def test_excluir_produto_requer_admin(client, usuario_admin_token):
    headers = {"Authorization": f"Bearer {usuario_admin_token}"}
    client.post("/produtos", json={
        "sku": "TESTE-2", "nome": "Produto 2",
        "preco_compra": 10, "preco_venda": 15,
    }, headers=headers)

    # cria funcionário comum
    client.post("/auth/registrar", json={
        "nome": "Func", "email": "func@teste.com", "senha": "senha123", "papel": "funcionario",
    })
    login_func = client.post("/auth/login", json={"email": "func@teste.com", "senha": "senha123"})
    headers_func = {"Authorization": f"Bearer {login_func.json()['access_token']}"}

    produto_id = client.get("/produtos", headers=headers).json()[0]["id"]
    resp = client.delete(f"/produtos/{produto_id}", headers=headers_func)
    assert resp.status_code == 403  # funcionário não pode excluir
