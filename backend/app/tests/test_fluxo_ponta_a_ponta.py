"""
Fluxo completo da demonstração: produto -> vendas em dias distintos -> baixa de
estoque persistida -> previsão -> recomendação/alerta -> pedido -> recebimento.
Inclui verificação de persistência com banco em ARQUIVO e nova conexão
(equivalente a reiniciar o sistema).
"""
from datetime import datetime, timedelta

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app


def _h(token):
    return {"Authorization": f"Bearer {token}"}


def _cadastrar_produto(client, token, **kw):
    dados = {"sku": "E2E-1", "nome": "Produto E2E", "preco_compra": 4, "preco_venda": 9,
             "estoque_atual": 400, "estoque_minimo": 20, "estoque_maximo": 600,
             "prazo_entrega_dias": 5}
    dados.update(kw)
    r = client.post("/produtos", json=dados, headers=_h(token))
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _lancar_historico(client, token, produto_id, dias=100, base=6):
    rng = np.random.default_rng(7)
    hoje = datetime.utcnow().replace(hour=12, minute=0, second=0, microsecond=0)
    for i in range(dias, 0, -1):
        data = hoje - timedelta(days=i)
        qtd = max(1, int(base + (2 if data.weekday() >= 5 else 0) + rng.normal(0, 1)))
        r = client.post("/vendas", json={"itens": [{"produto_id": produto_id, "quantidade": qtd}],
                                         "data_hora": data.isoformat()}, headers=_h(token))
        assert r.status_code == 201, r.text
        # reposição para o estoque não acabar durante o histórico
        if i % 10 == 0:
            client.post("/estoque/movimentacoes", json={"produto_id": produto_id, "tipo": "entrada",
                        "quantidade": 80, "motivo": "reposição de teste"}, headers=_h(token))


def test_ciclo_completo_cadastro_venda_previsao_alerta_pedido(client, usuario_admin_token):
    t = usuario_admin_token
    pid = _cadastrar_produto(client, t)
    _lancar_historico(client, t, pid)

    estoque_antes = client.get(f"/produtos/{pid}", headers=_h(t)).json()["estoque_atual"]
    # venda de hoje baixa o estoque
    assert client.post("/vendas", json={"itens": [{"produto_id": pid, "quantidade": 7}]},
                       headers=_h(t)).status_code == 201
    assert client.get(f"/produtos/{pid}", headers=_h(t)).json()["estoque_atual"] == estoque_antes - 7

    # previsão -> três modelos com MAE/RMSE/MAPE e um melhor modelo
    assert client.post("/previsoes/gerar", headers=_h(t)).status_code == 200
    prev = client.get(f"/previsoes?produto_id={pid}", headers=_h(t)).json()
    assert {p["metodo"] for p in prev} == {"media_movel", "regressao_linear", "random_forest"}
    assert all(p["mae"] is not None and p["rmse"] is not None for p in prev)
    assert sum(p["melhor_modelo"] for p in prev) == 1

    # recomendação coerente com o prazo de entrega informado
    rec = client.get(f"/recomendacoes?produto_id={pid}", headers=_h(t)).json()[0]
    assert rec["prazo_entrega_dias"] == 5
    assert rec["ponto_de_pedido"] >= rec["media_vendas_dia"] * 5
    assert rec["dias_ate_ruptura"] == pytest.approx(rec["estoque_atual"] / rec["media_vendas_dia"], abs=0.1)

    # estoque crítico: ajuste para quase zero e nova previsão -> risco alto + alerta
    client.post("/estoque/movimentacoes", json={"produto_id": pid, "tipo": "ajuste", "quantidade": 3,
                "motivo": "inventário"}, headers=_h(t))
    client.post("/previsoes/gerar", headers=_h(t))
    rec = client.get(f"/recomendacoes?produto_id={pid}", headers=_h(t)).json()[0]
    assert rec["risco"] == "alto" and rec["quantidade_recomendada"] > 0
    tipos = {a["tipo"] for a in client.get("/alertas", headers=_h(t)).json() if a["produto_id"] == pid}
    assert "previsao_ruptura" in tipos

    # pedido de reposição a partir da recomendação; só vira estoque ao receber
    r = client.post("/pedidos", json={"produto_id": pid, "quantidade": rec["quantidade_recomendada"],
                    "recomendacao_id": rec["id"]}, headers=_h(t))
    assert r.status_code == 201 and r.json()["status"] == "pendente"
    pedido = r.json()
    assert client.get(f"/produtos/{pid}", headers=_h(t)).json()["estoque_atual"] == 3
    rr = client.post(f"/pedidos/{pedido['id']}/receber", headers=_h(t))
    assert rr.status_code == 200 and rr.json()["status"] == "recebido"
    assert client.get(f"/produtos/{pid}", headers=_h(t)).json()["estoque_atual"] == 3 + pedido["quantidade"]
    # receber duas vezes é recusado (sem entrada duplicada)
    assert client.post(f"/pedidos/{pedido['id']}/receber", headers=_h(t)).status_code == 400
    movs = client.get(f"/estoque/movimentacoes?produto_id={pid}", headers=_h(t)).json()
    assert any(f"pedido #{pedido['id']}" in (m["motivo"] or "") for m in movs)


def test_venda_futura_e_sem_saldo_sao_recusadas(client, usuario_admin_token):
    t = usuario_admin_token
    pid = _cadastrar_produto(client, t, estoque_atual=5)
    futuro = (datetime.utcnow() + timedelta(days=3)).isoformat()
    assert client.post("/vendas", json={"itens": [{"produto_id": pid, "quantidade": 1}],
                                        "data_hora": futuro}, headers=_h(t)).status_code == 400
    r = client.post("/vendas", json={"itens": [{"produto_id": pid, "quantidade": 99}]}, headers=_h(t))
    assert r.status_code == 400 and "insuficiente" in r.json()["detail"].lower()
    assert client.get(f"/produtos/{pid}", headers=_h(t)).json()["estoque_atual"] == 5


def test_previsao_sem_vendas_responde_erro_claro(client, usuario_admin_token):
    r = client.post("/previsoes/gerar", headers=_h(usuario_admin_token))
    assert r.status_code == 400 and "histórico" in r.json()["detail"]


def test_endpoints_exigem_autenticacao(client):
    for rota in ("/produtos", "/previsoes", "/recomendacoes", "/alertas", "/pedidos"):
        assert client.get(rota).status_code in (401, 403)


def test_persistencia_apos_reiniciar(tmp_path):
    """Grava em um banco em arquivo, descarta engine/sessão e reabre: os dados continuam lá."""
    url = f"sqlite:///{tmp_path/'persistencia.db'}"
    eng1 = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng1)
    S1 = sessionmaker(bind=eng1)

    def override(S):
        def _get():
            db = S()
            try:
                yield db
            finally:
                db.close()
        return _get

    app.dependency_overrides[get_db] = override(S1)
    with TestClient(app) as c:
        c.post("/auth/registrar", json={"nome": "A", "email": "a@x.com", "senha": "senha123", "papel": "admin"})
        tk = c.post("/auth/login", json={"email": "a@x.com", "senha": "senha123"}).json()["access_token"]
        pid = _cadastrar_produto(c, tk, estoque_atual=50)
        assert c.post("/vendas", json={"itens": [{"produto_id": pid, "quantidade": 8}]},
                      headers=_h(tk)).status_code == 201
    eng1.dispose()   # "desliga" o sistema

    eng2 = create_engine(url, connect_args={"check_same_thread": False})   # "liga" de novo
    app.dependency_overrides[get_db] = override(sessionmaker(bind=eng2))
    with TestClient(app) as c:
        tk = c.post("/auth/login", json={"email": "a@x.com", "senha": "senha123"}).json()["access_token"]
        assert c.get(f"/produtos/{pid}", headers=_h(tk)).json()["estoque_atual"] == 42
        assert len(c.get("/vendas", headers=_h(tk)).json()) == 1
    app.dependency_overrides.clear()
    eng2.dispose()
