"""Regra de reposição: prazo de entrega, estoque de segurança por item e risco."""
import pytest
from app import models
from app.ml.pipeline import calcular_reposicao, classificar_risco, z_nivel_servico


def test_z_do_nivel_de_servico():
    assert z_nivel_servico(0.95) == pytest.approx(1.645, abs=0.001)
    assert z_nivel_servico(0.84) < z_nivel_servico(0.99)


def test_estoque_de_seguranca_cresce_com_prazo_e_variabilidade():
    base = calcular_reposicao(10, 2, 4, 50)
    assert calcular_reposicao(10, 2, 16, 50)["estoque_seguranca"] > base["estoque_seguranca"]  # prazo maior
    assert calcular_reposicao(10, 6, 4, 50)["estoque_seguranca"] > base["estoque_seguranca"]  # mais variável
    # sem variabilidade não há estoque de segurança, mas o prazo ainda entra no ponto de pedido
    sem_var = calcular_reposicao(10, 0, 4, 50)
    assert sem_var["estoque_seguranca"] == 0 and sem_var["ponto_de_pedido"] == 40


def test_formula_da_quantidade_recomendada():
    # μ=10, L=5, R=30, σ=0 -> alvo = 10*(5+30) = 350; estoque 100 -> pedir 250
    assert calcular_reposicao(10, 0, 5, 100, 30)["quantidade_recomendada"] == 250
    # estoque acima do alvo -> não pede
    assert calcular_reposicao(10, 0, 5, 400, 30)["quantidade_recomendada"] == 0


def test_prazo_maior_exige_pedido_maior_e_antecipa_risco():
    curto = calcular_reposicao(10, 3, 2, 60)
    longo = calcular_reposicao(10, 3, 10, 60)
    assert longo["quantidade_recomendada"] > curto["quantidade_recomendada"]
    # 12 dias de estoque: com prazo de 2 dias é médio; com 14 dias de prazo é alto
    assert classificar_risco(12, 2) == models.NivelRisco.MEDIO
    assert classificar_risco(12, 14) == models.NivelRisco.ALTO


def test_risco_sem_vendas_e_baixo():
    assert classificar_risco(None) == models.NivelRisco.BAIXO
    assert calcular_reposicao(0, 0, 3, 10)["dias_ate_ruptura"] is None
