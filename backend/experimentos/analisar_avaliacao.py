"""
Análise do Experimento 1: lê resultados/walkforward_previsoes.csv.gz e
resultados/legado_holdout.csv e gera as tabelas (CSV) usadas no artigo.

Execução:  python -m experimentos.analisar_avaliacao
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from scipy import stats

from experimentos.comum import RESULTADOS, ORIGENS_VALIDACAO, ORIGENS_TESTE, HORIZONTES, DIAS

MODELOS = ["media_movel", "regressao_linear", "random_forest"]
CHAVE = ["semente", "regime", "sku"]
rng = np.random.default_rng(2026)


def metricas(g):
    e = (g["real"] - g["previsto"]).abs()
    y = g["real"]
    nz = y != 0
    return pd.Series({
        "mae": e.mean(), "rmse": np.sqrt(((g["real"] - g["previsto"]) ** 2).mean()),
        "wape": e.sum() / y.sum() * 100 if y.sum() > 0 else np.nan,
        "mape": (e[nz] / y[nz]).mean() * 100 if nz.any() else np.nan,
        "n_dias": len(g), "n_dias_zero": int((~nz).sum()),
    })


def ic_bootstrap(d, n=10000):
    d = np.asarray(d, dtype=float)
    medias = rng.choice(d, size=(n, len(d)), replace=True).mean(axis=1)
    return float(np.percentile(medias, 2.5)), float(np.percentile(medias, 97.5))


def comparar(df, col, base="media_movel"):
    """Wilcoxon pareado (por série) de cada modelo contra a base, em `col` (menor é melhor)."""
    linhas = []
    for m in [x for x in df.columns if x != base]:
        d = (df[m] - df[base]).dropna()
        d_nz = d[d != 0]
        p = stats.wilcoxon(d, zero_method="wilcox").pvalue if len(d_nz) >= 6 else np.nan
        lo, hi = ic_bootstrap(d)
        linhas.append(dict(modelo=m, base=base, n_series=len(d), n_empates=int((d == 0).sum()),
                           dif_media=d.mean(), ic95_inf=lo, ic95_sup=hi,
                           mediana_dif=d.median(), pct_series_melhor=float((d < 0).mean() * 100),
                           p_wilcoxon=p))
    return pd.DataFrame(linhas)


def main():
    wf = pd.read_csv(f"{RESULTADOS}/walkforward_previsoes.csv.gz")
    # ------------------------------------------------ 1) walk-forward por horizonte
    linhas = []
    for h in HORIZONTES:
        sub = wf[(wf["passo"] <= h) & (wf["origem"] + h <= DIAS)]
        m = sub.groupby(CHAVE + ["modelo"]).apply(metricas, include_groups=False).reset_index()
        m["horizonte"] = h
        linhas.append(m)
    por_serie_h = pd.concat(linhas)
    por_serie_h.to_csv(f"{RESULTADOS}/metricas_por_serie_walkforward.csv", index=False, float_format="%.4f")
    resumo = (por_serie_h.groupby(["horizonte", "regime", "modelo"])
              .agg(mae_medio=("mae", "mean"), mae_dp=("mae", "std"), rmse_medio=("rmse", "mean"),
                   wape_medio=("wape", "mean"), wape_mediano=("wape", "median"),
                   wape_q1=("wape", lambda s: s.quantile(.25)), wape_q3=("wape", lambda s: s.quantile(.75)),
                   mape_medio=("mape", "mean"), n_series=("mae", "size")).reset_index())
    resumo.to_csv(f"{RESULTADOS}/tabela_walkforward_por_horizonte.csv", index=False, float_format="%.3f")

    # testes por horizonte (MAE por série; apenas 14 dias é o horizonte operacional de avaliação)
    testes = []
    for (h, reg), g in por_serie_h.groupby(["horizonte", "regime"]):
        pv = g.pivot_table(index=CHAVE, columns="modelo", values="mae")
        t = comparar(pv, "mae"); t["horizonte"] = h; t["regime"] = reg; t["metrica"] = "mae"
        testes.append(t)
    for h, g in por_serie_h.groupby("horizonte"):
        pv = g.pivot_table(index=CHAVE, columns="modelo", values="mae")
        t = comparar(pv, "mae"); t["horizonte"] = h; t["regime"] = "todos"; t["metrica"] = "mae"
        testes.append(t)
    pd.concat(testes).to_csv(f"{RESULTADOS}/testes_walkforward.csv", index=False, float_format="%.4f")

    # ------------------------------------------------ 2) protocolo do sistema (validação -> teste), h = 14
    h = 14
    val = wf[wf["origem"].isin(ORIGENS_VALIDACAO) & (wf["passo"] <= h)]
    tst = wf[wf["origem"].isin(ORIGENS_TESTE) & (wf["passo"] <= h)]
    mval = val.groupby(CHAVE + ["modelo"]).apply(metricas, include_groups=False).reset_index()
    mtst = tst.groupby(CHAVE + ["modelo"]).apply(metricas, include_groups=False).reset_index()
    escolhido = (mval.sort_values(["semente", "regime", "sku", "mae", "modelo"],
                                  key=lambda s: s.map({m: i for i, m in enumerate(MODELOS)}) if s.name == "modelo" else s)
                 .groupby(CHAVE).first()["modelo"].rename("escolhido").reset_index())
    pt = mtst.pivot_table(index=CHAVE, columns="modelo", values="mae").reset_index().merge(escolhido, on=CHAVE)
    pt["selecao_validacao"] = pt.apply(lambda r: r[r["escolhido"]], axis=1)
    pt["melhor_no_teste_oraculo"] = pt[MODELOS].min(axis=1)
    pt["melhor_no_teste_modelo"] = pt[MODELOS].idxmin(axis=1)
    pt.to_csv(f"{RESULTADOS}/protocolo_sistema_mae_por_serie.csv", index=False, float_format="%.4f")

    # métricas completas do teste por modelo e para a seleção
    sel_rows = mtst.merge(escolhido, on=CHAVE)
    sel_rows = sel_rows[sel_rows["modelo"] == sel_rows["escolhido"]].assign(modelo="selecao_validacao")
    todas = pd.concat([mtst, sel_rows.drop(columns="escolhido")])
    resumo2 = (todas.groupby(["regime", "modelo"])
               .agg(mae_medio=("mae", "mean"), mae_dp=("mae", "std"), rmse_medio=("rmse", "mean"),
                    wape_medio=("wape", "mean"), wape_mediano=("wape", "median"),
                    wape_q1=("wape", lambda s: s.quantile(.25)), wape_q3=("wape", lambda s: s.quantile(.75)),
                    mape_medio=("mape", "mean"), n_series=("mae", "size")).reset_index())
    tudo = (todas.groupby("modelo")
            .agg(mae_medio=("mae", "mean"), mae_dp=("mae", "std"), rmse_medio=("rmse", "mean"),
                 wape_medio=("wape", "mean"), wape_mediano=("wape", "median"),
                 wape_q1=("wape", lambda s: s.quantile(.25)), wape_q3=("wape", lambda s: s.quantile(.75)),
                 mape_medio=("mape", "mean"), n_series=("mae", "size")).reset_index().assign(regime="todos"))
    pd.concat([resumo2, tudo]).to_csv(f"{RESULTADOS}/tabela_protocolo_sistema.csv", index=False, float_format="%.3f")

    t2 = []
    for reg, g in list(pt.groupby("regime")) + [("todos", pt)]:
        pv = g.set_index(CHAVE)[MODELOS + ["selecao_validacao"]]
        t = comparar(pv, "mae"); t["regime"] = reg; t2.append(t)
    pd.concat(t2).to_csv(f"{RESULTADOS}/testes_protocolo_sistema.csv", index=False, float_format="%.4f")

    # sensibilidade 1: teste sobre o WAPE por série (livre de escala)
    wp = mtst.pivot_table(index=CHAVE, columns="modelo", values="wape")
    tw = comparar(wp, "wape"); tw["regime"] = "todos"; tw["metrica"] = "wape_pp"
    # sensibilidade 2 (conservadora): agrega por (semente, regime) -> n = 10 unidades, pois séries
    # da mesma semente compartilham o calendário de promoções e o regime reaproveita a sequência aleatória
    agg = pt.groupby(["semente", "regime"])[MODELOS + ["selecao_validacao"]].mean()
    ta = comparar(agg, "mae"); ta["regime"] = "agregado_semente_regime"; ta["metrica"] = "mae"
    pd.concat([tw, ta]).to_csv(f"{RESULTADOS}/testes_sensibilidade.csv", index=False, float_format="%.4f")
    print("\n== Sensibilidade ==\n", pd.concat([tw, ta]).round(4).to_string())

    sel = dict(
        pct_selecao_acertou_melhor_no_teste=float((pt["escolhido"] == pt["melhor_no_teste_modelo"]).mean() * 100),
        mae_selecao=float(pt["selecao_validacao"].mean()), mae_oraculo=float(pt["melhor_no_teste_oraculo"].mean()),
        **{f"pct_escolhido_{m}": float((pt["escolhido"] == m).mean() * 100) for m in MODELOS})
    pd.Series(sel).to_csv(f"{RESULTADOS}/selecao_modelo.csv", header=["valor"], float_format="%.3f")

    # ------------------------------------------------ 3) efeito do vazamento (mesmos dados)
    lg = pd.read_csv(f"{RESULTADOS}/legado_holdout.csv")
    # a média móvel não usa variáveis: é a mesma nas condições A e B (copiada para B)
    mm = lg[(lg["condicao"] == "A_legado_com_vazamento") & (lg["modelo"] == "media_movel")].copy()
    mm["condicao"] = "B_corrigido_1passo"
    lg = pd.concat([lg, mm], ignore_index=True)
    resumo_lg = (lg.groupby(["condicao", "modelo"]).agg(mae=("mae", "mean"), rmse=("rmse", "mean"),
                                                        mape=("mape", "mean"), n=("mae", "size")).reset_index())
    # condição C: o protocolo novo (walk-forward, multipasso) sobre as mesmas séries, janela de teste = origens de teste
    c = mtst.groupby("modelo").agg(mae=("mae", "mean"), rmse=("rmse", "mean"), mape=("mape", "mean"),
                                   n=("mae", "size")).reset_index().assign(condicao="C_protocolo_novo_multipasso")
    resumo_lg = pd.concat([resumo_lg, c[resumo_lg.columns]])
    resumo_lg.to_csv(f"{RESULTADOS}/tabela_efeito_vazamento.csv", index=False, float_format="%.3f")
    t3 = []
    for cond, g in lg.groupby("condicao"):
        pv = g.pivot_table(index=CHAVE, columns="modelo", values="mae")
        t = comparar(pv, "mae"); t["condicao"] = cond; t3.append(t)
    pc = mtst.pivot_table(index=CHAVE, columns="modelo", values="mae")
    t = comparar(pc, "mae"); t["condicao"] = "C_protocolo_novo_multipasso"; t3.append(t)
    pd.concat(t3).to_csv(f"{RESULTADOS}/testes_efeito_vazamento.csv", index=False, float_format="%.4f")

    # ------------------------------------------------ 4) intermitência
    z = (wf[wf["passo"] == 1].groupby("regime")["real"].apply(lambda s: float((s == 0).mean() * 100))
         .rename("pct_dias_com_venda_zero"))
    z.to_csv(f"{RESULTADOS}/intermitencia.csv", float_format="%.2f")

    pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30)
    print("\n== Protocolo do sistema (teste, h=14) ==\n", pd.concat([resumo2, tudo]).round(2).to_string())
    print("\n== Testes protocolo ==\n", pd.concat(t2).round(4).to_string())
    print("\n== Seleção ==\n", pd.Series(sel).round(2).to_string())
    print("\n== Efeito do vazamento ==\n", resumo_lg.round(2).to_string())
    print("\n== Testes vazamento ==\n", pd.concat(t3).round(4).to_string())
    print("\n== Intermitência ==\n", z.round(1).to_string())
    print("\n== Walk-forward por horizonte (todos) ==")
    print(resumo.groupby(["horizonte", "modelo"])[["mae_medio", "wape_medio"]].mean().round(2).to_string())


if __name__ == "__main__":
    main()
