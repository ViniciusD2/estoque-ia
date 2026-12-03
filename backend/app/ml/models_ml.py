"""
Modelos de previsão de demanda e avaliação temporal.

Três modelos, da linha de base ao mais flexível:
1. Média móvel (14 dias) — linha de base.
2. Regressão linear sobre as variáveis de features.py.
3. Random Forest (200 árvores, profundidade 6).

DESENHO DA AVALIAÇÃO (corrige as falhas apontadas no parecer):
- Todos os modelos são avaliados da MESMA forma: previsão MULTIPASSO
  RECURSIVA de H_AVALIACAO dias a partir de uma "origem" (só dados anteriores
  à origem; os dias seguintes são previstos usando as próprias previsões).
- A avaliação usa janelas deslizantes (walk-forward, origem expansível) em
  várias origens, e não uma única janela de teste.
- A SELEÇÃO do melhor modelo é feita em origens de VALIDAÇÃO e o erro
  reportado vem de origens de TESTE posteriores e distintas (seleção
  aninhada no tempo), evitando que o erro reportado seja o do critério de
  escolha.
- As variáveis não usam informação do dia previsto (ver features.py).

Os dados do projeto são sintéticos (ver app/seed.py); qualquer conclusão
vale para esses dados.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor

from app.ml.features import (
    COLUNAS_FEATURES, LINHAS_AQUECIMENTO, construir_serie_diaria,
    gerar_features, features_de_historico,
)

H_AVALIACAO = 14          # horizonte (dias) de cada janela de avaliação
JANELA_MEDIA_MOVEL = 14
MIN_DIAS_PARA_ML = 35     # histórico mínimo para treinar regressão/RF
MIN_DIAS_ANINHADA = 90    # histórico mínimo para validação + teste separados
N_ORIGENS_VALIDACAO = 2
N_ORIGENS_TESTE = 2
METODOS = ("media_movel", "regressao_linear", "random_forest")


@dataclass
class ResultadoPrevisao:
    metodo: str
    valor_previsto_periodo: float      # soma prevista no horizonte operacional
    media_diaria_prevista: float
    mae: Optional[float] = None        # erro nas origens de TESTE
    rmse: Optional[float] = None
    mape: Optional[float] = None
    wape: Optional[float] = None       # sum|e| / sum(y): robusto a séries com zeros
    mae_validacao: Optional[float] = None   # critério usado na seleção
    melhor_modelo: bool = False
    avaliacao_aninhada: bool = False   # True se validação e teste foram separados


# ---------------------------------------------------------------- métricas
def calcular_metricas(y: np.ndarray, p: np.ndarray) -> dict:
    y = np.asarray(y, dtype=float); p = np.asarray(p, dtype=float)
    e = np.abs(y - p)
    mask = y != 0
    return {
        "mae": float(e.mean()),
        "rmse": float(np.sqrt(((y - p) ** 2).mean())),
        "mape": float(np.mean(e[mask] / y[mask]) * 100) if mask.any() else None,
        "wape": float(e.sum() / y.sum() * 100) if y.sum() > 0 else None,
    }


# ------------------------------------------------------- modelos (fábrica)
def _criar_modelo(metodo: str):
    if metodo == "regressao_linear":
        return LinearRegression()
    if metodo == "random_forest":
        return RandomForestRegressor(n_estimators=200, max_depth=6,
                                     random_state=42, min_samples_leaf=2, n_jobs=1)
    raise ValueError(metodo)


def _treinar(metodo: str, datas: pd.DatetimeIndex, y: np.ndarray):
    """Treina o modelo supervisionado só com dados de `datas`/`y` (passado)."""
    diario = pd.DataFrame({"data": datas, "quantidade": y})
    f = gerar_features(diario).iloc[LINHAS_AQUECIMENTO:].dropna()
    modelo = _criar_modelo(metodo)
    modelo.fit(f[COLUNAS_FEATURES].values, f["quantidade"].values)
    return modelo


def prever_multipasso(metodo: str, datas: pd.DatetimeIndex, y: np.ndarray, horizonte: int,
                      modelo=None) -> np.ndarray:
    """
    Previsão recursiva de `horizonte` dias após o fim de `y`. Nenhum valor
    real posterior à origem é usado: cada passo realimenta a própria previsão.
    """
    y = np.asarray(y, dtype=float)
    hist = list(y)
    ultimo = pd.Timestamp(datas[-1])
    if metodo == "media_movel":
        preds = []
        for _ in range(horizonte):
            p = float(np.mean(hist[-JANELA_MEDIA_MOVEL:])) if hist else 0.0
            preds.append(p); hist.append(p)
        return np.array(preds)
    if modelo is None:
        modelo = _treinar(metodo, datas, y)
    preds = []
    for k in range(1, horizonte + 1):
        data = ultimo + pd.Timedelta(days=k)
        x = features_de_historico(hist, data, len(hist))
        p = float(max(modelo.predict(np.array([x]))[0], 0.0))
        preds.append(p); hist.append(p)
    return np.array(preds)


# --------------------------------------------------- avaliação walk-forward
def avaliar_origem(metodo: str, datas: pd.DatetimeIndex, y: np.ndarray,
                   origem: int, horizonte: int = H_AVALIACAO):
    """Treina com y[:origem] e prevê y[origem:origem+horizonte]. Devolve (real, previsto)."""
    real = y[origem:origem + horizonte]
    prev = prever_multipasso(metodo, datas[:origem], y[:origem], len(real))
    return real, prev


def definir_origens(n: int, horizonte: int = H_AVALIACAO):
    """
    Devolve (origens_validacao, origens_teste, aninhada). Com histórico longo,
    as origens de teste são as últimas janelas disjuntas e as de validação as
    imediatamente anteriores. Com histórico curto, usa-se um único holdout
    (validação = teste), o que é sinalizado em `aninhada=False`.
    """
    if n >= MIN_DIAS_ANINHADA:
        teste = [n - horizonte * k for k in range(N_ORIGENS_TESTE, 0, -1)]
        val = [teste[0] - horizonte * k for k in range(N_ORIGENS_VALIDACAO, 0, -1)]
        return val, teste, True
    if n >= MIN_DIAS_PARA_ML + horizonte:
        o = [n - horizonte]
        return o, o, False
    return [], [], False


def _erros_em_origens(metodo, datas, y, origens, horizonte):
    reais, prevs = [], []
    for o in origens:
        r, p = avaliar_origem(metodo, datas, y, o, horizonte)
        reais.append(r); prevs.append(p)
    return np.concatenate(reais), np.concatenate(prevs)


def avaliar_modelos(datas: pd.DatetimeIndex, y: np.ndarray, horizonte: int = H_AVALIACAO) -> Dict[str, dict]:
    """
    Para cada modelo devolve {'validacao': métricas, 'teste': métricas}.
    Vazio se o histórico for curto demais.
    """
    val, teste, aninhada = definir_origens(len(y), horizonte)
    if not teste:
        return {}
    saida = {}
    for m in METODOS:
        rv, pv = _erros_em_origens(m, datas, y, val, horizonte) if aninhada else (None, None)
        rt, pt = _erros_em_origens(m, datas, y, teste, horizonte)
        saida[m] = {
            "validacao": calcular_metricas(rv, pv) if aninhada else calcular_metricas(rt, pt),
            "teste": calcular_metricas(rt, pt),
            "aninhada": aninhada,
        }
    return saida


def escolher_modelo(avaliacao: Dict[str, dict]) -> Optional[str]:
    """Seleciona pelo menor MAE de VALIDAÇÃO (desempate: ordem de simplicidade)."""
    if not avaliacao:
        return None
    return min(METODOS, key=lambda m: (avaliacao[m]["validacao"]["mae"], METODOS.index(m)))


# ------------------------------------------------------------- produto
def gerar_previsoes_produto(vendas_df: pd.DataFrame, produto_id: int, horizonte_dias: int = 30,
                            h_avaliacao: int = H_AVALIACAO) -> List[ResultadoPrevisao]:
    """
    Pipeline completo para um produto: série diária -> avaliação walk-forward
    dos três modelos -> seleção em validação -> previsão MULTIPASSO do
    horizonte operacional com cada modelo retreinado em toda a série.
    """
    diario = construir_serie_diaria(vendas_df, produto_id)
    if diario.empty:
        return []
    datas = pd.DatetimeIndex(diario["data"])
    y = diario["quantidade"].values.astype(float)

    avaliacao = avaliar_modelos(datas, y, h_avaliacao)
    escolhido = escolher_modelo(avaliacao)

    resultados: List[ResultadoPrevisao] = []
    for m in METODOS:
        if m != "media_movel" and len(y) < MIN_DIAS_PARA_ML:
            resultados.append(ResultadoPrevisao(m, 0.0, 0.0))
            continue
        prev = prever_multipasso(m, datas, y, horizonte_dias)
        r = ResultadoPrevisao(m, float(prev.sum()), float(prev.mean()))
        if m in avaliacao:
            t = avaliacao[m]["teste"]
            r.mae, r.rmse, r.mape, r.wape = t["mae"], t["rmse"], t["mape"], t["wape"]
            r.mae_validacao = avaliacao[m]["validacao"]["mae"]
            r.avaliacao_aninhada = avaliacao[m]["aninhada"]
        r.melhor_modelo = (m == escolhido)
        resultados.append(r)
    return resultados
