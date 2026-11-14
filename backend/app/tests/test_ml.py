import numpy as np
import pandas as pd
import pytest

from app.ml.features import construir_serie_diaria, gerar_features, COLUNAS_FEATURES
from app.ml.models_ml import (
    prever_media_movel, prever_regressao_linear, prever_random_forest,
    gerar_previsoes_produto,
)


def _dataset_sintetico(dias=60, produto_id=1):
    """Gera um DataFrame de vendas sintético com tendência e ruído controlado,
    para testar o pipeline de ML de forma determinística."""
    rng = np.random.default_rng(42)
    datas = pd.date_range("2026-01-01", periods=dias, freq="D")
    linhas = []
    for i, d in enumerate(datas):
        qtd = max(0, int(5 + i * 0.05 + rng.normal(0, 1)))
        linhas.append({
            "produto_id": produto_id, "data": d, "quantidade": qtd,
            "preco_unitario": 10.0, "preco_venda_cadastrado": 10.0,
        })
    return pd.DataFrame(linhas)


def test_construir_serie_diaria_preenche_dias_sem_venda():
    df = _dataset_sintetico(dias=10)
    # remove um dia do meio para simular ausência de venda naquele dia
    df = df.drop(index=5).reset_index(drop=True)

    diario = construir_serie_diaria(df, produto_id=1)
    assert len(diario) == 10  # o dia removido deve ser reconstituído com 0
    assert diario["quantidade"].min() >= 0


def test_gerar_features_colunas_esperadas():
    df = _dataset_sintetico(dias=40)
    diario = construir_serie_diaria(df, produto_id=1)
    features = gerar_features(diario)
    for col in COLUNAS_FEATURES:
        assert col in features.columns
    assert features["dia_semana"].between(0, 6).all()


def test_previsao_media_movel_retorna_valor_nao_negativo():
    df = _dataset_sintetico(dias=40)
    diario = construir_serie_diaria(df, produto_id=1)
    features = gerar_features(diario)
    resultado = prever_media_movel(features, horizonte_dias=30)
    assert resultado.media_diaria_prevista >= 0
    assert resultado.valor_previsto_periodo >= 0


def test_previsao_regressao_linear_gera_metricas_com_historico_suficiente():
    df = _dataset_sintetico(dias=60)
    diario = construir_serie_diaria(df, produto_id=1)
    features = gerar_features(diario)
    resultado = prever_regressao_linear(features, horizonte_dias=30)
    assert resultado.mae is not None
    assert resultado.rmse is not None
    assert resultado.mae >= 0 and resultado.rmse >= 0


def test_previsao_random_forest_gera_metricas_com_historico_suficiente():
    df = _dataset_sintetico(dias=60)
    diario = construir_serie_diaria(df, produto_id=1)
    features = gerar_features(diario)
    resultado = prever_random_forest(features, horizonte_dias=30)
    assert resultado.mae is not None
    assert resultado.rmse is not None


def test_gerar_previsoes_produto_seleciona_melhor_modelo():
    df = _dataset_sintetico(dias=60)
    resultados = gerar_previsoes_produto(df, produto_id=1, horizonte_dias=30)
    assert len(resultados) == 3
    metodos = {r.metodo for r in resultados}
    assert metodos == {"media_movel", "regressao_linear", "random_forest"}

    marcados_melhor = [r for r in resultados if r.melhor_modelo]
    assert len(marcados_melhor) == 1  # exatamente um modelo deve ser eleito "melhor"


def test_gerar_previsoes_produto_sem_historico_retorna_vazio():
    df = pd.DataFrame(columns=["produto_id", "data", "quantidade", "preco_unitario", "preco_venda_cadastrado"])
    resultados = gerar_previsoes_produto(df, produto_id=999, horizonte_dias=30)
    assert resultados == []
