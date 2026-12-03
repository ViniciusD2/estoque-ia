"""
Experimento 1 — avaliação de previsão (walk-forward) em 160 séries sintéticas.

Para cada série (5 sementes x 2 regimes x 16 produtos), cada origem em ORIGENS
e cada modelo, treina só com o passado e prevê até 28 dias à frente de forma
recursiva. Saídas (em resultados/):
  walkforward_previsoes.csv   previsões brutas (série, origem, modelo, passo, real, previsto)
  legado_holdout.csv          avaliação original (com vazamento) vs. corrigida, mesmo protocolo

Execução:  python -m experimentos.run_avaliacao
"""
from __future__ import annotations
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

from app.ml.models_ml import METODOS, prever_multipasso, _treinar
from experimentos import legado
from experimentos.comum import RESULTADOS, DATAS, ORIGENS, H_MAX, cenarios


def processar(c):
    seed, regime, sku, y, promo = c
    linhas, leg = [], []
    for o in ORIGENS:
        passos = min(H_MAX, len(y) - o)
        for m in METODOS:
            if m == "media_movel":
                prev = prever_multipasso(m, DATAS[:o], y[:o], passos)
            else:
                prev = prever_multipasso(m, DATAS[:o], y[:o], passos, modelo=_treinar(m, DATAS[:o], y[:o]))
            for k in range(passos):
                linhas.append((seed, regime, sku, o, m, k + 1, y[o + k], prev[k]))
    # avaliação ORIGINAL (execução A) e mesma janela com variáveis corrigidas (um passo)
    dfL = legado.features_legado(DATAS, y, _promo_ffill(y, promo))
    dfC = legado.features_corrigidas_1passo(DATAS, y)
    for m in ("regressao_linear", "random_forest"):
        for cond, df, cols in (("A_legado_com_vazamento", dfL, legado.COLS_LEGADO),
                               ("B_corrigido_1passo", dfC, legado.COLS_CORRIGIDO_1PASSO)):
            yt, yp = legado.avaliar_holdout(m, df, cols)
            leg.append((seed, regime, sku, cond, m, float(np.mean(np.abs(yt - yp))),
                        float(np.sqrt(np.mean((yt - yp) ** 2))),
                        float(np.mean(np.abs(yt[yt != 0] - yp[yt != 0]) / yt[yt != 0]) * 100) if (yt != 0).any() else np.nan))
    yt, yp = legado.media_movel_recursiva(y)
    leg.append((seed, regime, sku, "A_legado_com_vazamento", "media_movel", float(np.mean(np.abs(yt - yp))),
                float(np.sqrt(np.mean((yt - yp) ** 2))),
                float(np.mean(np.abs(yt[yt != 0] - yp[yt != 0]) / yt[yt != 0]) * 100) if (yt != 0).any() else np.nan))
    return linhas, leg


def _promo_ffill(y, promo):
    """Preço do dia: em dias sem venda o preço é o do último dia com venda (como no código original)."""
    p = np.asarray(promo, dtype=float).copy()
    p[y == 0] = np.nan
    return pd.Series(p).ffill().bfill().fillna(0).values


if __name__ == "__main__":
    t0 = time.time()
    cs = cenarios()
    print(f"{len(cs)} séries; processando...", flush=True)
    with Pool(2) as pool:
        res = []
        for i, r in enumerate(pool.imap(processar, cs, chunksize=4), 1):
            res.append(r)
            if i % 20 == 0:
                print(f"  {i}/{len(cs)}  ({time.time() - t0:.0f}s)", flush=True)
    wf = pd.DataFrame([l for r in res for l in r[0]],
                      columns=["semente", "regime", "sku", "origem", "modelo", "passo", "real", "previsto"])
    wf.to_csv(f"{RESULTADOS}/walkforward_previsoes.csv.gz", index=False, float_format="%.4f")
    lg = pd.DataFrame([l for r in res for l in r[1]],
                      columns=["semente", "regime", "sku", "condicao", "modelo", "mae", "rmse", "mape"])
    lg.to_csv(f"{RESULTADOS}/legado_holdout.csv", index=False, float_format="%.4f")
    print(f"concluído em {time.time() - t0:.0f}s")
