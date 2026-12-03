"""
Análise do Experimento 2 (reposição). Lê resultados/simulacao_reposicao.csv.
Execução:  python -m experimentos.analisar_simulacao
"""
import numpy as np
import pandas as pd
from scipy import stats
from experimentos.comum import RESULTADOS

ORDEM = ["minimo_maximo_cadastro", "regra_estatica_dia60", "prev_media_movel",
         "prev_regressao_linear", "prev_random_forest"]


def main():
    d = pd.read_csv(f"{RESULTADOS}/simulacao_reposicao.csv")
    agg = (d.groupby(["prazo", "politica"])
           .agg(nivel_servico=("nivel_servico_unidades", "mean"),
                dias_ruptura=("dias_com_ruptura", "mean"),
                pct_series_com_ruptura=("dias_com_ruptura", lambda s: (s > 0).mean() * 100),
                estoque_medio=("estoque_medio", "mean"),
                pedidos=("pedidos", "mean"),
                unidades_perdidas=("unidades_perdidas", "mean"),
                custo_falta=("custo_falta", "mean"), custo_manter=("custo_manter", "mean"),
                custo_pedidos=("custo_pedidos", "mean"), custo_total=("custo_total", "mean"),
                n_series=("sku", "size")).reset_index())
    agg["politica"] = pd.Categorical(agg["politica"], ORDEM, ordered=True)
    agg = agg.sort_values(["prazo", "politica"])
    agg.to_csv(f"{RESULTADOS}/tabela_simulacao.csv", index=False, float_format="%.2f")

    # testes pareados por série contra o mínimo/máximo do cadastro e contra a regra estática
    linhas = []
    for prazo, g in d.groupby("prazo"):
        for metrica in ("custo_total", "dias_com_ruptura", "estoque_medio"):
            pv = g.pivot_table(index=["semente", "sku"], columns="politica", values=metrica)
            for base in ("minimo_maximo_cadastro", "regra_estatica_dia60"):
                for pol in ORDEM:
                    if pol == base:
                        continue
                    dif = (pv[pol] - pv[base]).dropna()
                    nz = dif[dif != 0]
                    p = stats.wilcoxon(dif).pvalue if len(nz) >= 6 else np.nan
                    linhas.append(dict(prazo=prazo, metrica=metrica, politica=pol, base=base,
                                       n=len(dif), dif_media=dif.mean(), pct_melhor=(dif < 0).mean() * 100,
                                       p_wilcoxon=p))
    pd.DataFrame(linhas).to_csv(f"{RESULTADOS}/testes_simulacao.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
    print(agg.round(2).to_string(index=False))
    t = pd.DataFrame(linhas)
    print(t[(t.metrica == "custo_total") & (t.base == "regra_estatica_dia60")].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
