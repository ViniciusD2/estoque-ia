"""
Preparação de dados (engenharia de variáveis) para o módulo de previsão.

REGRA CENTRAL (sem vazamento de informação): toda variável usada para
prever o dia t é calculada SOMENTE com informação disponível antes de t,
isto é, com as vendas dos dias t-1, t-2, ... e com o calendário (que é
conhecido com antecedência).

Variáveis:
- dia_semana (0=segunda ... 6=domingo), mes, fim_de_semana (0/1): calendário.
- media_movel_7/14/30: média das vendas dos 7/14/30 dias ANTERIORES a t
  (a janela termina em t-1; o próprio dia t nunca entra).
- lag_1, lag_7: vendas em t-1 e t-7.
- indice_tendencia: posição sequencial do dia na série (tendência linear).

A variável "promocao" da versão anterior foi REMOVIDA: ela era derivada do
preço praticado no próprio dia t, informação que não existe antes da venda
(vazamento). Ver docs/EXPERIMENTO.md e o artigo para o efeito dessa correção.
"""
from __future__ import annotations
from typing import Sequence

import numpy as np
import pandas as pd

COLUNAS_FEATURES = [
    "dia_semana", "mes", "fim_de_semana",
    "media_movel_7", "media_movel_14", "media_movel_30",
    "lag_1", "lag_7", "indice_tendencia",
]

JANELAS_MEDIA_MOVEL = (7, 14, 30)
# Primeiras linhas da série não têm histórico para lag_7 e médias confiáveis;
# são descartadas do treino (aquecimento).
LINHAS_AQUECIMENTO = 14


def construir_serie_diaria(vendas_df: pd.DataFrame, produto_id: int) -> pd.DataFrame:
    """
    Recebe um DataFrame com colunas [produto_id, data, quantidade, ...] e
    retorna a série diária agregada e completa de um produto (dias sem
    venda recebem quantidade = 0), com as colunas [data, quantidade].
    """
    df = vendas_df[vendas_df["produto_id"] == produto_id].copy()
    if df.empty:
        return pd.DataFrame(columns=["data", "quantidade"])

    df["data"] = pd.to_datetime(df["data"]).dt.normalize()
    diario = df.groupby("data").agg(quantidade=("quantidade", "sum")).reset_index()

    idx_completo = pd.date_range(diario["data"].min(), diario["data"].max(), freq="D")
    diario = diario.set_index("data").reindex(idx_completo)
    diario.index.name = "data"
    diario["quantidade"] = diario["quantidade"].fillna(0)
    return diario.reset_index()


def _calendario(datas: pd.DatetimeIndex | pd.Series) -> pd.DataFrame:
    datas = pd.DatetimeIndex(datas)
    out = pd.DataFrame(index=range(len(datas)))
    out["dia_semana"] = datas.dayofweek
    out["mes"] = datas.month
    out["fim_de_semana"] = (datas.dayofweek >= 5).astype(int)
    return out


def gerar_features(diario: pd.DataFrame) -> pd.DataFrame:
    """
    Adiciona as variáveis (vetorizado) ao DataFrame diário [data, quantidade].
    Cada linha t usa apenas as vendas anteriores a t.
    """
    df = diario.copy().reset_index(drop=True)
    cal = _calendario(df["data"])
    for c in cal.columns:
        df[c] = cal[c].values

    passado = df["quantidade"].shift(1)  # tudo é calculado a partir do dia anterior
    for j in JANELAS_MEDIA_MOVEL:
        df[f"media_movel_{j}"] = passado.rolling(j, min_periods=1).mean()
    df["lag_1"] = df["quantidade"].shift(1)
    df["lag_7"] = df["quantidade"].shift(7)
    df["indice_tendencia"] = np.arange(len(df))
    return df


def features_de_historico(historico: Sequence[float], data: pd.Timestamp, indice: int) -> list[float]:
    """
    Variáveis para prever o dia `data` (posição `indice` da série) a partir
    de uma lista de vendas passadas (reais ou já previstas). Usada na
    previsão multipasso recursiva; deve coincidir com `gerar_features`
    (garantido por teste automatizado).
    """
    h = list(historico)
    n = len(h)
    dia_semana = pd.Timestamp(data).dayofweek
    linha = [dia_semana, pd.Timestamp(data).month, int(dia_semana >= 5)]
    for j in JANELAS_MEDIA_MOVEL:
        janela = h[-j:] if n else [0.0]
        linha.append(float(np.mean(janela)))
    linha.append(float(h[-1]) if n >= 1 else np.nan)
    linha.append(float(h[-7]) if n >= 7 else np.nan)
    linha.append(float(indice))
    return linha
