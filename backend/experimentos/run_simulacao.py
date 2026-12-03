"""
Experimento 2 — decisão de reposição: quanto a previsão melhora a OPERAÇÃO?

Mesmas vendas sintéticas, políticas diferentes, dias 60 a 149 (90 dias):

  P1 minimo_maximo_cadastro   pede até o estoque máximo quando o estoque <= mínimo cadastrado
  P2 regra_estatica_dia60     ponto de pedido calculado UMA vez no dia 60 com a média histórica
                              (média e desvio até o dia 60) e nunca atualizado
  P3 prev_media_movel         ponto de pedido/nível-alvo recalculados a cada 7 dias (média móvel)
  P4 prev_regressao_linear    idem, com regressão linear (previsão multipasso)
  P5 prev_random_forest       idem, com Random Forest (previsão multipasso)

As políticas P2–P5 usam a regra do sistema (app.ml.pipeline.calcular_reposicao):
nível de serviço de 95%, cobertura R = 30 dias, e o prazo L do experimento.
Pedidos pendentes contam na posição de estoque (não se pede duas vezes o mesmo).
Vendas não atendidas são perdidas (sem pedido em carteira).

Parâmetros de custo (ILUSTRATIVOS, escolhidos pelo autor; não vêm de uma empresa):
  custo de manter = 0,1% do preço de compra por unidade ao dia
  custo por pedido = R$ 10
  custo de falta   = margem unitária (preço de venda − preço de compra) por unidade não vendida

Execução:  python -m experimentos.run_simulacao
"""
from __future__ import annotations
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

from app.ml.models_ml import prever_multipasso, _treinar
from app.ml.pipeline import calcular_reposicao
from app.simulacao import gerar_series
from experimentos.comum import RESULTADOS, DATAS, DIAS, sku_info

SEMENTES_SIM = [11, 12, 13]
PRAZOS = [2, 5, 10]
INICIO = 60
REVISAO = 7
COBERTURA = 30
NIVEL_SERVICO = 0.95
CUSTO_MANTER = 0.001
CUSTO_PEDIDO = 10.0
POLITICAS_PREV = {"prev_media_movel": "media_movel", "prev_regressao_linear": "regressao_linear",
                  "prev_random_forest": "random_forest"}
POLITICAS = ["minimo_maximo_cadastro", "regra_estatica_dia60"] + list(POLITICAS_PREV)


def parametros_previsao(y, dia, metodo):
    """(μ por horizonte acumulado, σ) usando só y[:dia]; horizonte máximo = prazo máx + cobertura."""
    h = max(PRAZOS) + COBERTURA
    if metodo == "media_movel":
        prev = prever_multipasso(metodo, DATAS[:dia], y[:dia], h)
    else:
        prev = prever_multipasso(metodo, DATAS[:dia], y[:dia], h, modelo=_treinar(metodo, DATAS[:dia], y[:dia]))
    sigma = float(np.std(y[max(0, dia - 60):dia], ddof=1))
    return prev, sigma


def simular(y, info, prazo, politica, params):
    """params: dict dia_de_revisao -> (prev, sigma) para políticas dinâmicas."""
    mu0 = float(np.mean(y[:INICIO])); sig0 = float(np.std(y[:INICIO], ddof=1))
    estoque = int(np.ceil(20 * mu0))
    chegadas = {}                       # dia -> qtd
    em_pedido = 0
    vendido = perdido = pedidos = 0
    dias_ruptura = 0
    soma_estoque = 0.0
    nivel_atual = None
    for dia in range(INICIO, DIAS):
        q = chegadas.pop(dia, 0)
        estoque += q; em_pedido -= q
        # (re)calcula parâmetros da política
        if politica == "regra_estatica_dia60":
            nivel_atual = calcular_reposicao(mu0, sig0, prazo, 0, COBERTURA, NIVEL_SERVICO)
        elif politica in POLITICAS_PREV and (dia - INICIO) % REVISAO == 0:
            prev, sigma = params[dia]
            demanda_total = float(prev[:prazo + COBERTURA].sum())
            mu = float(prev[:prazo + COBERTURA].mean())
            nivel_atual = calcular_reposicao(mu, sigma, prazo, 0, COBERTURA, NIVEL_SERVICO,
                                             demanda_prazo_e_cobertura=demanda_total)
        posicao = estoque + em_pedido
        if politica == "minimo_maximo_cadastro":
            if posicao <= info["minimo"]:
                qtd = max(0, info["maximo"] - posicao)
            else:
                qtd = 0
        else:
            alvo = nivel_atual["quantidade_recomendada"] + 0  # com estoque 0: = nível-alvo
            if posicao <= nivel_atual["ponto_de_pedido"]:
                qtd = max(0, alvo - posicao)
            else:
                qtd = 0
        if qtd > 0 and dia + prazo < DIAS:
            chegadas[dia + prazo] = chegadas.get(dia + prazo, 0) + int(qtd)
            em_pedido += int(qtd); pedidos += 1
        # vendas do dia
        d = int(y[dia]); v = min(d, estoque)
        vendido += v; perdido += d - v
        if d > estoque:
            dias_ruptura += 1
        estoque -= v
        soma_estoque += estoque
    n = DIAS - INICIO
    margem = info["preco_venda"] - info["preco_compra"]
    custo_falta = perdido * margem
    custo_manter = CUSTO_MANTER * info["preco_compra"] * soma_estoque
    custo_ped = CUSTO_PEDIDO * pedidos
    demanda = vendido + perdido
    return dict(nivel_servico_unidades=vendido / demanda * 100 if demanda else np.nan,
                dias_com_ruptura=dias_ruptura, estoque_medio=soma_estoque / n, pedidos=pedidos,
                unidades_perdidas=perdido, custo_falta=custo_falta, custo_manter=custo_manter,
                custo_pedidos=custo_ped, custo_total=custo_falta + custo_manter + custo_ped)


def processar(args):
    seed, sku, y = args
    info = sku_info()[sku]
    params = {m: {} for m in POLITICAS_PREV}
    for nome, metodo in POLITICAS_PREV.items():
        for dia in range(INICIO, DIAS, REVISAO):
            params[nome][dia] = parametros_previsao(y, dia, metodo)
    linhas = []
    for prazo in PRAZOS:
        for pol in POLITICAS:
            r = simular(y, info, prazo, pol, params.get(pol))
            linhas.append(dict(semente=seed, sku=sku, prazo=prazo, politica=pol, **r))
    return linhas


if __name__ == "__main__":
    t0 = time.time()
    tarefas = []
    for seed in SEMENTES_SIM:
        y = gerar_series(seed, DIAS, 1.0)
        tarefas += [(seed, sku, y[sku].astype(float)) for sku in y]
    print(f"{len(tarefas)} séries", flush=True)
    out = []
    with Pool(2) as pool:
        for i, r in enumerate(pool.imap(processar, tarefas), 1):
            out += r
            if i % 8 == 0:
                print(f"  {i}/{len(tarefas)} ({time.time() - t0:.0f}s)", flush=True)
    pd.DataFrame(out).to_csv(f"{RESULTADOS}/simulacao_reposicao.csv", index=False, float_format="%.4f")
    print(f"concluído em {time.time() - t0:.0f}s")
