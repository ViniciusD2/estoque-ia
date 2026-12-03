"""
Utilidades comuns dos experimentos (reprodutíveis).

Todos os cenários vêm de app.simulacao.gerar_series com SEMENTES fixas.
Uso (a partir de backend/):  python -m experimentos.run_avaliacao
"""
from __future__ import annotations
import os
import numpy as np
import pandas as pd

from app.simulacao import PRODUTOS_DEMO, PRAZO_ENTREGA_POR_PREFIXO, gerar_series

RESULTADOS = os.path.join(os.path.dirname(__file__), "resultados")
os.makedirs(RESULTADOS, exist_ok=True)

DIAS = 150
DATA_INICIO = pd.Timestamp("2026-06-16")          # terça-feira
DATAS = pd.date_range(DATA_INICIO, periods=DIAS, freq="D")
SEMENTES = [1, 2, 3, 4, 5]
REGIMES = {"normal": 1.0, "baixo_volume": 0.3}    # baixo_volume: muitos dias com venda zero
ORIGENS = [66, 80, 94, 108, 122, 136]             # walk-forward, passo de 14 dias
ORIGENS_VALIDACAO = [94, 108]                     # seleção do modelo
ORIGENS_TESTE = [122, 136]                        # avaliação final (como o sistema)
H_MAX = 28
HORIZONTES = [7, 14, 28]


def cenarios():
    """Gera [(semente, regime, sku, y, promo)] para todos os cenários."""
    saida = []
    for seed in SEMENTES:
        for regime, escala in REGIMES.items():
            y, promo = gerar_series(seed, DIAS, escala, retornar_promocao=True)
            for sku in y:
                saida.append((seed, regime, sku, y[sku].astype(float), promo[sku]))
    return saida


def sku_info():
    return {p[0]: dict(nome=p[1], categoria=p[2], preco_compra=p[3], preco_venda=p[4],
                       minimo=p[5], maximo=p[6], media_base=p[7]) for p in PRODUTOS_DEMO}
