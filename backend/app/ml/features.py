"""
Preparação de dados (feature engineering) para o módulo de previsão de demanda.

Etapa do pipeline de ML: transforma o histórico bruto de vendas (itens_venda)
em uma série temporal diária por produto, com as features usadas pelos
modelos de Regressão Linear e Random Forest.

Features geradas:
- dia_semana (0=segunda ... 6=domingo)
- mes
- fim_de_semana (0/1)
- media_movel_7 / media_movel_14 / media_movel_30: médias móveis das vendas
- lag_1 / lag_7: quantidade vendida no dia anterior e há 7 dias
- indice_tendencia: posição sequencial no tempo (captura tendência linear)
- promocao: indicador binário (1 se o preço praticado ficou abaixo do
  preço de venda cadastrado, usado como proxy simples de promoção,
  já que o dataset de demonstração não possui uma tabela dedicada)
"""
from __future__ import annotations
import pandas as pd
import numpy as np


COLUNAS_FEATURES = [
    "dia_semana", "mes", "fim_de_semana",
    "media_movel_7", "media_movel_14", "media_movel_30",
    "lag_1", "lag_7", "indice_tendencia", "promocao",
]


def construir_serie_diaria(vendas_df: pd.DataFrame, produto_id: int) -> pd.DataFrame:
    """
    Recebe um DataFrame com colunas [produto_id, data, quantidade, preco_unitario,
    preco_venda_cadastrado] e retorna a série diária agregada e completa
    (preenchendo dias sem venda com quantidade = 0) para um produto específico.
    """
    df = vendas_df[vendas_df["produto_id"] == produto_id].copy()
    if df.empty:
        return pd.DataFrame(columns=["data", "quantidade"])

    df["data"] = pd.to_datetime(df["data"]).dt.normalize()
    diario = df.groupby("data").agg(
        quantidade=("quantidade", "sum"),
        preco_unitario_medio=("preco_unitario", "mean"),
        preco_venda_cadastrado=("preco_venda_cadastrado", "first"),
    ).reset_index()

    # Preenche dias sem venda com 0 (essencial para série temporal correta)
    idx_completo = pd.date_range(diario["data"].min(), diario["data"].max(), freq="D")
    diario = diario.set_index("data").reindex(idx_completo)
    diario.index.name = "data"
    diario["quantidade"] = diario["quantidade"].fillna(0)
    diario["preco_unitario_medio"] = diario["preco_unitario_medio"].ffill().bfill()
    diario["preco_venda_cadastrado"] = diario["preco_venda_cadastrado"].ffill().bfill()
    diario = diario.reset_index()
    return diario


def gerar_features(diario: pd.DataFrame) -> pd.DataFrame:
    """Adiciona as colunas de features ao DataFrame diário de um produto."""
    df = diario.copy()
    df["dia_semana"] = df["data"].dt.weekday
    df["mes"] = df["data"].dt.month
    df["fim_de_semana"] = (df["dia_semana"] >= 5).astype(int)

    df["media_movel_7"] = df["quantidade"].rolling(7, min_periods=1).mean()
    df["media_movel_14"] = df["quantidade"].rolling(14, min_periods=1).mean()
    df["media_movel_30"] = df["quantidade"].rolling(30, min_periods=1).mean()

    df["lag_1"] = df["quantidade"].shift(1).fillna(0)
    df["lag_7"] = df["quantidade"].shift(7).fillna(0)

    df["indice_tendencia"] = np.arange(len(df))

    # Proxy simples de promoção: preço praticado no dia < preço de venda cadastrado
    df["promocao"] = (
        df["preco_unitario_medio"] < (df["preco_venda_cadastrado"] * 0.97)
    ).astype(int)

    return df
