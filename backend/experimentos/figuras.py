"""Figuras do artigo (PNG, escala de cinza, largura de coluna IEEE). Execução: python -m experimentos.figuras"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from experimentos.comum import RESULTADOS

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "font.size": 7, "axes.spines.top": False, "axes.spines.right": False})
FIG = os.path.join(RESULTADOS, "figuras"); os.makedirs(FIG, exist_ok=True)
ROT = {"media_movel": "Média móvel", "regressao_linear": "Regressão linear", "random_forest": "Random Forest"}
CINZA = {"media_movel": "#9a9a9a", "regressao_linear": "#4a4a4a", "random_forest": "#d6d6d6"}


def fig_vazamento():
    t = pd.read_csv(f"{RESULTADOS}/tabela_efeito_vazamento.csv")
    conds = [("A_legado_com_vazamento", "A: original\n(com vazamento)"),
             ("B_corrigido_1passo", "B: corrigido,\num passo"),
             ("C_protocolo_novo_multipasso", "C: corrigido,\nmultipasso")]
    fig, ax = plt.subplots(figsize=(3.4, 2.2), dpi=300)
    w = 0.26
    for j, m in enumerate(ROT):
        v = [float(t[(t.condicao == c) & (t.modelo == m)]["mae"].iloc[0]) for c, _ in conds]
        b = ax.bar(np.arange(3) + (j - 1) * w, v, w, label=ROT[m], color=CINZA[m], edgecolor="black", lw=0.5)
        for r in b:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.01, f"{r.get_height():.2f}".replace(".", ","),
                    ha="center", fontsize=5.5)
    ax.set_xticks(range(3)); ax.set_xticklabels([l for _, l in conds], fontsize=6.5)
    ax.set_ylabel("MAE médio (un./dia)"); ax.set_ylim(0, 1.08)
    ax.legend(fontsize=6, frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.12))
    plt.tight_layout(); plt.savefig(f"{FIG}/fig_vazamento.png"); plt.close()


def fig_wape_box():
    d = pd.read_csv(f"{RESULTADOS}/metricas_por_serie_walkforward.csv")
    d = d[d.horizonte == 14]
    fig, ax = plt.subplots(figsize=(3.4, 2.0), dpi=300)
    dados = [d[d.modelo == m]["wape"].dropna().values for m in ROT]
    bp = ax.boxplot(dados, tick_labels=[ROT[m] for m in ROT], patch_artist=True, widths=0.5,
                    medianprops=dict(color="black"), flierprops=dict(marker="o", markersize=2, alpha=.5))
    for p, m in zip(bp["boxes"], ROT):
        p.set_facecolor(CINZA[m])
    ax.set_ylabel("WAPE por série (%)"); ax.tick_params(axis="x", labelsize=6.5)
    plt.tight_layout(); plt.savefig(f"{FIG}/fig_wape_box.png"); plt.close()


def fig_horizonte():
    t = pd.read_csv(f"{RESULTADOS}/tabela_walkforward_por_horizonte.csv")
    g = t.groupby(["horizonte", "modelo"])["wape_medio"].mean().unstack()
    fig, ax = plt.subplots(figsize=(3.4, 1.9), dpi=300)
    for m, mk in zip(ROT, ["o", "s", "^"]):
        ax.plot(g.index, g[m], marker=mk, color="black" if m != "media_movel" else "#777", lw=1, ms=3.5,
                label=ROT[m], ls={"media_movel": "--", "regressao_linear": "-", "random_forest": ":"}[m])
    ax.set_xticks([7, 14, 28]); ax.set_xlabel("Horizonte de previsão (dias)"); ax.set_ylabel("WAPE médio (%)")
    ax.legend(fontsize=6, frameon=False)
    plt.tight_layout(); plt.savefig(f"{FIG}/fig_horizonte.png"); plt.close()


def fig_simulacao():
    t = pd.read_csv(f"{RESULTADOS}/tabela_simulacao.csv")
    nomes = {"minimo_maximo_cadastro": "Mín./máx. do cadastro", "regra_estatica_dia60": "Regra estática (dia 60)",
             "prev_media_movel": "Previsão: média móvel", "prev_regressao_linear": "Previsão: regr. linear",
             "prev_random_forest": "Previsão: Random Forest"}
    est = {"minimo_maximo_cadastro": ("black", "-", "o"), "regra_estatica_dia60": ("#666", "--", "s"),
           "prev_media_movel": ("#999", "-.", "^"), "prev_regressao_linear": ("#333", ":", "D"),
           "prev_random_forest": ("#bbb", "-", "v")}
    fig, axs = plt.subplots(1, 2, figsize=(3.4, 2.0), dpi=300)
    for pol, (c, ls, mk) in est.items():
        g = t[t.politica == pol].sort_values("prazo")
        axs[0].plot(g.prazo, g.nivel_servico, color=c, ls=ls, marker=mk, ms=3, lw=1, label=nomes[pol])
        axs[1].plot(g.prazo, g.custo_total, color=c, ls=ls, marker=mk, ms=3, lw=1)
    for a in axs: a.set_xticks([2, 5, 10]); a.set_xlabel("Prazo de entrega (dias)")
    axs[0].set_ylabel("Unidades atendidas (%)"); axs[1].set_ylabel("Custo total médio (R$)")
    fig.legend(fontsize=5.3, frameon=False, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.02))
    plt.tight_layout(rect=(0, 0.2, 1, 1)); plt.savefig(f"{FIG}/fig_simulacao.png"); plt.close()


if __name__ == "__main__":
    fig_vazamento(); fig_wape_box(); fig_horizonte(); fig_simulacao()
    print("figuras em", FIG)
