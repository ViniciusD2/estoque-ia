def _criar_produto(client, headers, estoque=20):
    resp = client.post("/produtos", json={
        "sku": "PROD-V1", "nome": "Produto Venda",
        "preco_compra": 5, "preco_venda": 10,
        "estoque_atual": estoque, "estoque_minimo": 5, "estoque_maximo": 100,
    }, headers=headers)
    return resp.json()["id"]


def test_registrar_venda_atualiza_estoque(client, usuario_admin_token):
    headers = {"Authorization": f"Bearer {usuario_admin_token}"}
    produto_id = _criar_produto(client, headers, estoque=20)

    resp = client.post("/vendas", json={
        "itens": [{"produto_id": produto_id, "quantidade": 5}]
    }, headers=headers)
    assert resp.status_code == 201
    dados = resp.json()
    assert dados["valor_total"] == 50.0  # 5 unidades * preco_venda 10

    produto = client.get(f"/produtos/{produto_id}", headers=headers).json()
    assert produto["estoque_atual"] == 15  # 20 - 5


def test_venda_com_estoque_insuficiente_falha(client, usuario_admin_token):
    headers = {"Authorization": f"Bearer {usuario_admin_token}"}
    produto_id = _criar_produto(client, headers, estoque=3)

    resp = client.post("/vendas", json={
        "itens": [{"produto_id": produto_id, "quantidade": 10}]
    }, headers=headers)
    assert resp.status_code == 400

    # Garante que o estoque não foi alterado após a falha
    produto = client.get(f"/produtos/{produto_id}", headers=headers).json()
    assert produto["estoque_atual"] == 3


def test_movimentacao_entrada_aumenta_estoque(client, usuario_admin_token):
    headers = {"Authorization": f"Bearer {usuario_admin_token}"}
    produto_id = _criar_produto(client, headers, estoque=10)

    resp = client.post("/estoque/movimentacoes", json={
        "produto_id": produto_id, "tipo": "entrada", "quantidade": 25, "motivo": "Compra"
    }, headers=headers)
    assert resp.status_code == 201

    produto = client.get(f"/produtos/{produto_id}", headers=headers).json()
    assert produto["estoque_atual"] == 35


def test_movimentacao_ajuste_define_valor_absoluto(client, usuario_admin_token):
    headers = {"Authorization": f"Bearer {usuario_admin_token}"}
    produto_id = _criar_produto(client, headers, estoque=10)

    client.post("/estoque/movimentacoes", json={
        "produto_id": produto_id, "tipo": "ajuste", "quantidade": 42, "motivo": "Inventário"
    }, headers=headers)

    produto = client.get(f"/produtos/{produto_id}", headers=headers).json()
    assert produto["estoque_atual"] == 42
