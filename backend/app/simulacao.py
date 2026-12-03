"""
Gerador de dados SINTÉTICOS de demanda (usado pelo seed e pelos experimentos).

Os números NÃO representam vendas reais de nenhuma empresa. O gerador combina
média base por produto, tendência linear, efeito de fim de semana, semanas
promocionais ocasionais e ruído gaussiano. Por ser conhecido, serve para medir
se os modelos recuperam padrões sintéticos, não para afirmar desempenho real.
"""
from __future__ import annotations
import numpy as np

DIAS_HISTORICO = 150

# Prazo de entrega (dias) por prefixo de SKU: perecíveis chegam mais rápido.
PRAZO_ENTREGA_POR_PREFIXO = {"ALM": 5, "BEB": 3, "LIM": 4, "HIG": 4, "PAD": 1, "HOR": 2}


PRODUTOS_DEMO = [
    # (sku, nome, categoria, preco_compra, preco_venda, estoque_min, estoque_max, media_base, tendencia, sazonal_fds)
    ("ALM-001", "Arroz Branco 5kg", "Alimentos", 18.00, 26.90, 30, 300, 8.0, 0.01, 1.3),
    ("ALM-002", "Feijão Carioca 1kg", "Alimentos", 6.50, 9.90, 40, 400, 10.0, 0.00, 1.2),
    ("ALM-003", "Óleo de Soja 900ml", "Alimentos", 5.80, 8.50, 30, 300, 7.5, -0.01, 1.1),
    ("ALM-004", "Açúcar Refinado 1kg", "Alimentos", 3.20, 5.20, 40, 350, 6.0, 0.00, 1.1),
    ("BEB-001", "Refrigerante Cola 2L", "Bebidas", 6.00, 9.90, 25, 250, 9.0, 0.02, 1.6),
    ("BEB-002", "Água Mineral 500ml (fardo)", "Bebidas", 12.00, 18.00, 15, 150, 4.0, 0.01, 1.4),
    ("BEB-003", "Suco de Laranja 1L", "Bebidas", 5.50, 8.90, 20, 200, 3.5, 0.00, 1.2),
    ("LIM-001", "Detergente Neutro 500ml", "Limpeza", 1.80, 3.20, 25, 250, 4.0, 0.00, 0.9),
    ("LIM-002", "Sabão em Pó 1kg", "Limpeza", 9.50, 14.90, 15, 150, 2.5, 0.00, 0.9),
    ("LIM-003", "Desinfetante 1L", "Limpeza", 4.20, 6.90, 20, 200, 3.0, 0.00, 0.9),
    ("HIG-001", "Papel Higiênico (12 rolos)", "Higiene", 16.00, 24.90, 20, 200, 3.5, 0.015, 1.0),
    ("HIG-002", "Sabonete Líquido 250ml", "Higiene", 5.00, 8.50, 20, 200, 2.5, 0.00, 0.9),
    ("PAD-001", "Pão de Forma Integral", "Padaria", 4.50, 7.90, 15, 100, 5.0, -0.02, 1.3),
    ("PAD-002", "Bolo de Chocolate (unid.)", "Padaria", 8.00, 15.90, 5, 40, 1.5, 0.00, 1.5),
    ("HOR-001", "Tomate Salada (kg)", "Hortifruti", 3.50, 6.90, 20, 120, 6.0, 0.00, 1.2),
    ("HOR-002", "Banana Prata (kg)", "Hortifruti", 2.20, 4.50, 20, 120, 7.0, 0.00, 1.0),
]

FORNECEDORES_DEMO = [
    ("Distribuidora Central LTDA", "contato@distribuidoracentral.com.br", "12.345.678/0001-90"),
    ("Atacadão Bom Preço", "vendas@atacadaobompreco.com.br", "23.456.789/0001-01"),
    ("Fornecedor Regional Norte", "comercial@fornecedorregional.com.br", "34.567.890/0001-12"),
]


def gerar_venda_diaria(media_base: float, tendencia: float, sazonal_fds: float,
                        dia_indice: int, dia_semana: int, promocao: bool) -> int:
    """Gera a quantidade vendida simulada para um produto em um dia específico."""
    valor = media_base * (1 + tendencia * dia_indice / 30)  # tendência ao longo do tempo
    if dia_semana >= 5:  # sábado/domingo
        valor *= sazonal_fds
    if promocao:
        valor *= 1.4
    valor += np.random.normal(0, media_base * 0.25)  # ruído
    return max(0, int(round(valor)))




def gerar_series(seed: int, dias: int = DIAS_HISTORICO, escala: float = 1.0,
                 produtos=None, inicio_weekday: int = 1,
                 retornar_promocao: bool = False):
    """
    Demanda diária SEM restrição de estoque, por SKU, com semente própria.
    `escala` < 1 gera séries de baixo volume (com muitos dias de venda zero).
    """
    produtos = produtos or PRODUTOS_DEMO
    rng = np.random.default_rng(seed)
    saida = {p[0]: np.zeros(dias, dtype=int) for p in produtos}
    promos = {p[0]: np.zeros(dias, dtype=bool) for p in produtos}
    for dia in range(dias):
        dia_semana = (inicio_weekday + dia) % 7   # 0=segunda; padrão: 16/06/2026 (terça)
        em_promocao = (dia // 7) % 6 == 0
        for sku, _n, _c, _pc, _pv, _emin, _emax, media_base, tend, saz in produtos:
            promo = em_promocao and rng.random() < 0.3
            valor = media_base * escala * (1 + tend * dia / 30)
            if dia_semana >= 5:
                valor *= saz
            if promo:
                valor *= 1.4
            valor += rng.normal(0, media_base * escala * 0.25)
            saida[sku][dia] = max(0, int(round(valor)))
            promos[sku][dia] = promo
    return (saida, promos) if retornar_promocao else saida
