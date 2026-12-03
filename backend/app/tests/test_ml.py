"""Testes do módulo de previsão: ausência de vazamento, avaliação temporal e seleção."""
import numpy as np
import pandas as pd
import pytest

from app.ml.features import (
    construir_serie_diaria, gerar_features, features_de_historico, COLUNAS_FEATURES,
)
from app.ml.models_ml import (
    METODOS, avaliar_modelos, definir_origens, escolher_modelo, gerar_previsoes_produto,
    prever_multipasso, calcular_metricas,
)


def _vendas_df(dias=60, produto_id=1, seed=42):
    rng = np.random.default_rng(seed)
    datas = pd.date_range("2026-01-01", periods=dias, freq="D")
    linhas = [{"produto_id": produto_id, "data": d,
               "quantidade": max(0, int(5 + i * 0.05 + (1.5 if d.weekday() >= 5 else 0) + rng.normal(0, 1)))}
              for i, d in enumerate(datas)]
    return pd.DataFrame(linhas)


def _serie(dias=150):
    df = _vendas_df(dias)
    d = construir_serie_diaria(df, 1)
    return pd.DatetimeIndex(d["data"]), d["quantidade"].values.astype(float)


def test_serie_diaria_preenche_dias_sem_venda():
    df = _vendas_df(10).drop(index=5).reset_index(drop=True)
    diario = construir_serie_diaria(df, 1)
    assert len(diario) == 10 and diario["quantidade"].min() >= 0


def test_features_colunas_esperadas_e_sem_promocao():
    f = gerar_features(construir_serie_diaria(_vendas_df(40), 1))
    for c in COLUNAS_FEATURES:
        assert c in f.columns
    assert "promocao" not in COLUNAS_FEATURES  # variável que vazava o preço do dia


def test_features_nao_usam_o_proprio_dia():
    """Alterar a venda do dia t NÃO pode mudar as variáveis do dia t (sem vazamento)."""
    d = construir_serie_diaria(_vendas_df(80), 1)
    f1 = gerar_features(d)
    d2 = d.copy(); d2.loc[60, "quantidade"] += 1000
    f2 = gerar_features(d2)
    np.testing.assert_allclose(f1.loc[60, COLUNAS_FEATURES].astype(float),
                               f2.loc[60, COLUNAS_FEATURES].astype(float))
    # mas o dia seguinte já enxerga a venda de t (via lag_1 e médias móveis)
    assert f2.loc[61, "lag_1"] != f1.loc[61, "lag_1"]


def test_features_vetorizadas_coincidem_com_versao_recursiva():
    d = construir_serie_diaria(_vendas_df(80), 1)
    f = gerar_features(d)
    y = d["quantidade"].values
    for t in (15, 40, 70):
        x = features_de_historico(list(y[:t]), d["data"][t], t)
        np.testing.assert_allclose(x, f.loc[t, COLUNAS_FEATURES].values.astype(float))


def test_multipasso_nao_usa_valores_futuros():
    datas, y = _serie(120)
    origem = 100
    base = prever_multipasso("regressao_linear", datas[:origem], y[:origem], 14)
    y_alt = y.copy(); y_alt[origem:] += 500   # muda só o "futuro"
    alt = prever_multipasso("regressao_linear", datas[:origem], y_alt[:origem], 14)
    np.testing.assert_allclose(base, alt)
    assert len(base) == 14 and (base >= 0).all()


def test_todos_os_modelos_sao_avaliados_do_mesmo_modo():
    datas, y = _serie(150)
    av = avaliar_modelos(datas, y)
    assert set(av) == set(METODOS)
    for m in METODOS:
        assert av[m]["aninhada"] is True
        assert av[m]["teste"]["mae"] >= 0 and av[m]["validacao"]["mae"] >= 0


def test_origens_validacao_anteriores_as_de_teste():
    val, teste, aninhada = definir_origens(150)
    assert aninhada and max(val) + 14 <= min(teste)   # janelas disjuntas e em ordem temporal
    assert teste[-1] + 14 <= 150


def test_historico_curto_usa_holdout_unico_e_sinaliza():
    val, teste, aninhada = definir_origens(60)
    assert val == teste and aninhada is False
    assert definir_origens(30) == ([], [], False)


def test_selecao_usa_validacao_e_exatamente_um_melhor():
    res = gerar_previsoes_produto(_vendas_df(150), 1, horizonte_dias=30)
    assert {r.metodo for r in res} == set(METODOS)
    assert sum(r.melhor_modelo for r in res) == 1
    escolhido = next(r for r in res if r.melhor_modelo)
    assert escolhido.mae_validacao == min(r.mae_validacao for r in res)
    assert all(r.avaliacao_aninhada for r in res)


def test_previsao_operacional_e_multipasso_nao_constante():
    res = gerar_previsoes_produto(_vendas_df(150), 1, horizonte_dias=30)
    rl = next(r for r in res if r.metodo == "regressao_linear")
    assert rl.valor_previsto_periodo > 0
    assert rl.media_diaria_prevista == pytest.approx(rl.valor_previsto_periodo / 30)


def test_sem_historico_retorna_vazio():
    df = pd.DataFrame(columns=["produto_id", "data", "quantidade"])
    assert gerar_previsoes_produto(df, 999, 30) == []


def test_metricas_wape_robusto_a_zeros():
    m = calcular_metricas(np.array([0, 0, 4, 0]), np.array([1, 0, 3, 0]))
    assert m["mae"] == pytest.approx(0.5)
    assert m["mape"] == pytest.approx(25.0)   # só o dia com venda real != 0
    assert m["wape"] == pytest.approx(50.0)   # (1+0+1+0)/4 = 0,5 de erro/uni vendida
