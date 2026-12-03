"""
Reprodução da avaliação ORIGINAL (execução A do artigo), mantida apenas para
medir o efeito do vazamento sobre os mesmos dados:

- features com média móvel que INCLUI o próprio dia e variável `promocao`
  (preço do dia < 97% do preço cadastrado);
- uma única janela de teste (últimos 14 dias);
- regressão/RF avaliadas um passo à frente, com as features calculadas sobre a
  série observada (que contém o valor a ser previsto);
- média móvel avaliada de forma recursiva.

Não é usado pelo sistema: o código de produção está em app/ml.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor

COLS_LEGADO = ["dia_semana", "mes", "fim_de_semana", "media_movel_7", "media_movel_14",
               "media_movel_30", "lag_1", "lag_7", "indice_tendencia", "promocao"]
COLS_CORRIGIDO_1PASSO = [c for c in COLS_LEGADO if c != "promocao"]


def features_legado(datas, y, promo):
    df = pd.DataFrame({"data": datas, "quantidade": y})
    df["dia_semana"] = df["data"].dt.dayofweek
    df["mes"] = df["data"].dt.month
    df["fim_de_semana"] = (df["dia_semana"] >= 5).astype(int)
    for j in (7, 14, 30):   # VAZAMENTO: a janela inclui o dia t
        df[f"media_movel_{j}"] = df["quantidade"].rolling(j, min_periods=1).mean()
    df["lag_1"] = df["quantidade"].shift(1).fillna(0)
    df["lag_7"] = df["quantidade"].shift(7).fillna(0)
    df["indice_tendencia"] = np.arange(len(df))
    df["promocao"] = np.asarray(promo, dtype=int)   # VAZAMENTO: preço do próprio dia
    return df


def features_corrigidas_1passo(datas, y):
    """Mesmas colunas, mas calculadas só com o passado (ver app/ml/features.py)."""
    from app.ml.features import gerar_features
    f = gerar_features(pd.DataFrame({"data": datas, "quantidade": y}))
    return f.fillna(0)   # primeiras linhas sem histórico (mesmo tratamento do código original)


def avaliar_holdout(modelo_nome, df, cols, n_teste=14):
    X, y = df[cols].values, df["quantidade"].values
    Xtr, Xte, ytr, yte = X[:-n_teste], X[-n_teste:], y[:-n_teste], y[-n_teste:]
    if modelo_nome == "regressao_linear":
        m = LinearRegression()
    else:
        m = RandomForestRegressor(n_estimators=200, max_depth=6, random_state=42, min_samples_leaf=2, n_jobs=1)
    m.fit(Xtr, ytr)
    return yte, np.clip(m.predict(Xte), 0, None)


def media_movel_recursiva(y, n_teste=14, janela=14):
    hist = list(y[:-n_teste]); preds = []
    for _ in range(n_teste):
        p = float(np.mean(hist[-janela:])); preds.append(p); hist.append(p)
    return y[-n_teste:], np.array(preds)
