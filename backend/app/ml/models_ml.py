"""
Modelos de previsão de demanda.

Implementa e compara três abordagens, da mais simples à mais robusta,
conforme exigido no escopo acadêmico do projeto:

1. Média Móvel (baseline ingênuo) — usa a média das últimas N vendas
   diárias como previsão constante para os próximos dias.
2. Regressão Linear — modelo linear sobre as features temporais,
   captura tendência simples.
3. Random Forest Regressor — modelo de ensemble não-linear, captura
   interações entre features (dia da semana, sazonalidade, lags etc.).

Avaliação: divisão TEMPORAL (não aleatória) em treino/teste, já que
séries temporais não podem ser embaralhadas sem gerar vazamento de
dados (data leakage). As métricas calculadas são MAE, RMSE e MAPE.

IMPORTANTE (honestidade científica): os coeficientes e métricas aqui
gerados refletem o comportamento real dos algoritmos sobre os dados
fornecidos. Quando os dados são sintéticos (ver app/seed.py), isso é
identificado explicitamente na origem dos dados e deve ser citado como
tal em qualquer relatório ou artigo científico derivado deste projeto.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

from app.ml.features import COLUNAS_FEATURES, construir_serie_diaria, gerar_features

TAMANHO_TESTE_DIAS = 14  # janela de teste (holdout) ao final da série
MIN_DIAS_PARA_ML = 21    # mínimo de histórico para treinar regressão/RF com confiança


@dataclass
class ResultadoPrevisao:
    metodo: str
    valor_previsto_periodo: float   # soma prevista para o horizonte solicitado
    media_diaria_prevista: float
    mae: Optional[float]
    rmse: Optional[float]
    mape: Optional[float]
    melhor_modelo: bool = False


def _mape(y_true: np.ndarray, y_pred: np.ndarray) -> Optional[float]:
    """MAPE ignorando dias com venda real igual a zero (para evitar divisão por zero)."""
    mask = y_true != 0
    if mask.sum() == 0:
        return None
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def prever_media_movel(df_features: pd.DataFrame, horizonte_dias: int, janela: int = 14) -> ResultadoPrevisao:
    """Baseline: previsão = média das últimas `janela` observações reais."""
    serie = df_features["quantidade"].values
    if len(serie) < TAMANHO_TESTE_DIAS + 5:
        media = float(np.mean(serie)) if len(serie) else 0.0
        return ResultadoPrevisao("media_movel", media * horizonte_dias, media, None, None, None)

    treino = serie[:-TAMANHO_TESTE_DIAS]
    teste = serie[-TAMANHO_TESTE_DIAS:]

    # Previsão "andando" no tempo: a cada passo do teste, usa a média móvel
    # das últimas `janela` observações disponíveis até aquele ponto.
    historico = list(treino)
    preds = []
    for _ in teste:
        janela_dados = historico[-janela:] if len(historico) >= janela else historico
        pred = np.mean(janela_dados) if janela_dados else 0.0
        preds.append(pred)
        historico.append(pred)  # walk-forward sem usar o valor real (avaliação honesta)

    preds = np.array(preds)
    mae = float(mean_absolute_error(teste, preds))
    rmse = float(np.sqrt(mean_squared_error(teste, preds)))
    mape = _mape(teste, preds)

    media_final = float(np.mean(serie[-janela:]))
    return ResultadoPrevisao("media_movel", media_final * horizonte_dias, media_final, mae, rmse, mape)


def _preparar_xy(df_features: pd.DataFrame):
    X = df_features[COLUNAS_FEATURES].values
    y = df_features["quantidade"].values
    return X, y


def prever_regressao_linear(df_features: pd.DataFrame, horizonte_dias: int) -> ResultadoPrevisao:
    if len(df_features) < MIN_DIAS_PARA_ML:
        return ResultadoPrevisao("regressao_linear", 0.0, 0.0, None, None, None)

    X, y = _preparar_xy(df_features)
    X_treino, X_teste = X[:-TAMANHO_TESTE_DIAS], X[-TAMANHO_TESTE_DIAS:]
    y_treino, y_teste = y[:-TAMANHO_TESTE_DIAS], y[-TAMANHO_TESTE_DIAS:]

    modelo = LinearRegression()
    modelo.fit(X_treino, y_treino)
    preds_teste = np.clip(modelo.predict(X_teste), 0, None)

    mae = float(mean_absolute_error(y_teste, preds_teste))
    rmse = float(np.sqrt(mean_squared_error(y_teste, preds_teste)))
    mape = _mape(y_teste, preds_teste)

    # Retreina com todos os dados disponíveis para gerar a previsão futura real
    modelo_final = LinearRegression().fit(X, y)
    ultima_linha = df_features[COLUNAS_FEATURES].iloc[[-1]].values
    pred_diaria = float(max(modelo_final.predict(ultima_linha)[0], 0))

    return ResultadoPrevisao("regressao_linear", pred_diaria * horizonte_dias, pred_diaria, mae, rmse, mape)


def prever_random_forest(df_features: pd.DataFrame, horizonte_dias: int) -> ResultadoPrevisao:
    if len(df_features) < MIN_DIAS_PARA_ML:
        return ResultadoPrevisao("random_forest", 0.0, 0.0, None, None, None)

    X, y = _preparar_xy(df_features)
    X_treino, X_teste = X[:-TAMANHO_TESTE_DIAS], X[-TAMANHO_TESTE_DIAS:]
    y_treino, y_teste = y[:-TAMANHO_TESTE_DIAS], y[-TAMANHO_TESTE_DIAS:]

    modelo = RandomForestRegressor(
        n_estimators=200, max_depth=6, random_state=42, min_samples_leaf=2
    )
    modelo.fit(X_treino, y_treino)
    preds_teste = np.clip(modelo.predict(X_teste), 0, None)

    mae = float(mean_absolute_error(y_teste, preds_teste))
    rmse = float(np.sqrt(mean_squared_error(y_teste, preds_teste)))
    mape = _mape(y_teste, preds_teste)

    modelo_final = RandomForestRegressor(
        n_estimators=200, max_depth=6, random_state=42, min_samples_leaf=2
    ).fit(X, y)
    ultima_linha = df_features[COLUNAS_FEATURES].iloc[[-1]].values
    pred_diaria = float(max(modelo_final.predict(ultima_linha)[0], 0))

    return ResultadoPrevisao("random_forest", pred_diaria * horizonte_dias, pred_diaria, mae, rmse, mape)


def gerar_previsoes_produto(vendas_df: pd.DataFrame, produto_id: int, horizonte_dias: int = 30):
    """
    Executa o pipeline completo para um produto: monta a série diária,
    gera as features e roda os três modelos, retornando a lista de
    resultados e indicando qual obteve o menor MAE (melhor modelo).
    """
    diario = construir_serie_diaria(vendas_df, produto_id)
    if diario.empty:
        return []

    df_features = gerar_features(diario)

    resultados = [
        prever_media_movel(df_features, horizonte_dias),
        prever_regressao_linear(df_features, horizonte_dias),
        prever_random_forest(df_features, horizonte_dias),
    ]

    # Define o melhor modelo pelo menor MAE entre os que puderam ser avaliados
    avaliaveis = [r for r in resultados if r.mae is not None]
    if avaliaveis:
        melhor = min(avaliaveis, key=lambda r: r.mae)
        for r in resultados:
            r.melhor_modelo = (r is melhor)
    else:
        for r in resultados:
            r.melhor_modelo = False

    return resultados
