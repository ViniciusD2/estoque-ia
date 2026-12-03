"""
Pipeline de negócio: liga o módulo de ML às regras de reposição e alertas.

REGRA DE REPOSIÇÃO (política de revisão periódica com prazo de entrega):

    μ   = demanda diária prevista (média da previsão multipasso do horizonte)
    L   = prazo de entrega do produto, em dias (cadastro do produto)
    R   = período de cobertura desejado, em dias (padrão: 30)
    σ   = desvio-padrão da demanda diária nos últimos 60 dias
    z   = quantil do nível de serviço (95% -> 1,645)

    estoque de segurança   SS  = z · σ · √L
    ponto de pedido        PP  = μ · L + SS
    nível-alvo             S   = μ · (L + R) + SS      (aprox. pela previsão
                                  multipasso acumulada em L+R dias)
    quantidade recomendada Q   = máx(0, S − estoque atual)
    dias até a ruptura     DR  = estoque atual / μ

O estoque de segurança é por item (depende de σ e de L), e não mais uma
constante de sete dias. A recomendação cobre o prazo de entrega, pois o
pedido feito hoje só chega daqui a L dias.
"""
from __future__ import annotations
from datetime import datetime
from statistics import NormalDist
from typing import List, Optional

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app import models
from app.ml.features import construir_serie_diaria
from app.ml.models_ml import gerar_previsoes_produto, ResultadoPrevisao, prever_multipasso, METODOS

HORIZONTE_PADRAO_DIAS = 30      # período de cobertura R
NIVEL_SERVICO_PADRAO = 0.95
JANELA_DESVIO_DIAS = 60


def carregar_vendas_dataframe(db: Session) -> pd.DataFrame:
    """Monta o DataFrame de vendas históricas usado como entrada do módulo de ML."""
    rows = (
        db.query(models.ItemVenda.produto_id, models.Venda.data_hora,
                 models.ItemVenda.quantidade, models.ItemVenda.preco_unitario)
        .join(models.Venda, models.ItemVenda.venda_id == models.Venda.id)
        .all()
    )
    cols = ["produto_id", "data", "quantidade", "preco_unitario"]
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)


def z_nivel_servico(nivel: float) -> float:
    nivel = min(max(nivel, 0.5), 0.999)
    return NormalDist().inv_cdf(nivel)


def calcular_reposicao(media_dia: float, sigma_dia: float, prazo_dias: int,
                       estoque_atual: int, cobertura_dias: int = HORIZONTE_PADRAO_DIAS,
                       nivel_servico: float = NIVEL_SERVICO_PADRAO,
                       demanda_prazo_e_cobertura: Optional[float] = None) -> dict:
    """Função pura (testável) com a regra de reposição descrita no topo do módulo."""
    z = z_nivel_servico(nivel_servico)
    seguranca = z * sigma_dia * np.sqrt(max(prazo_dias, 0))
    ponto_pedido = media_dia * prazo_dias + seguranca
    demanda = demanda_prazo_e_cobertura if demanda_prazo_e_cobertura is not None \
        else media_dia * (prazo_dias + cobertura_dias)
    nivel_alvo = demanda + seguranca
    quantidade = max(0, int(np.ceil(nivel_alvo - estoque_atual)))
    dias_ruptura = (estoque_atual / media_dia) if media_dia > 0 else None
    return {
        "estoque_seguranca": int(np.ceil(seguranca)),
        "ponto_de_pedido": int(np.ceil(ponto_pedido)),
        "quantidade_recomendada": quantidade,
        "dias_ate_ruptura": dias_ruptura,
    }


def classificar_risco(dias_ate_ruptura: float | None, prazo_dias: int = 3) -> models.NivelRisco:
    """Alto: o estoque acaba antes de um pedido feito hoje chegar (ou em até 7 dias)."""
    if dias_ate_ruptura is None:
        return models.NivelRisco.BAIXO
    if dias_ate_ruptura <= max(7, prazo_dias):
        return models.NivelRisco.ALTO
    if dias_ate_ruptura <= max(15, prazo_dias + 7):
        return models.NivelRisco.MEDIO
    return models.NivelRisco.BAIXO


def gerar_previsoes_e_recomendacoes_produto(
    db: Session, produto: models.Produto, vendas_df: pd.DataFrame,
    horizonte_dias: int = HORIZONTE_PADRAO_DIAS, nivel_servico: float = NIVEL_SERVICO_PADRAO,
) -> None:
    prazo = int(produto.prazo_entrega_dias or 0)
    horizonte_total = horizonte_dias + prazo
    resultados: List[ResultadoPrevisao] = gerar_previsoes_produto(vendas_df, produto.id, horizonte_total)
    if not resultados:
        return

    previsoes = {}
    for r in resultados:
        p = models.Previsao(
            produto_id=produto.id, metodo=r.metodo, horizonte_dias=horizonte_total,
            valor_previsto=round(r.valor_previsto_periodo, 2),
            media_diaria_prevista=round(r.media_diaria_prevista, 3),
            mae=r.mae, rmse=r.rmse, mape=r.mape, wape=r.wape,
            mae_validacao=r.mae_validacao, avaliacao_aninhada=r.avaliacao_aninhada,
            melhor_modelo=r.melhor_modelo,
        )
        db.add(p); db.flush()
        previsoes[r.metodo] = p

    # Sem avaliação possível (histórico curto) cai para a média móvel (linha de base).
    melhor = next((r for r in resultados if r.melhor_modelo),
                  next(r for r in resultados if r.metodo == "media_movel"))
    media_dia = melhor.media_diaria_prevista

    diario = construir_serie_diaria(vendas_df, produto.id)
    recentes = diario["quantidade"].values[-JANELA_DESVIO_DIAS:]
    sigma = float(np.std(recentes, ddof=1)) if len(recentes) > 1 else 0.0

    calc = calcular_reposicao(
        media_dia, sigma, prazo, produto.estoque_atual, horizonte_dias, nivel_servico,
        demanda_prazo_e_cobertura=melhor.valor_previsto_periodo,
    )
    risco = classificar_risco(calc["dias_ate_ruptura"], prazo)

    rec = models.Recomendacao(
        produto_id=produto.id, previsao_id=previsoes[melhor.metodo].id,
        estoque_atual=produto.estoque_atual, media_vendas_dia=round(media_dia, 3),
        demanda_prevista_periodo=round(melhor.valor_previsto_periodo, 2),
        estoque_seguranca=calc["estoque_seguranca"],
        dias_ate_ruptura=round(calc["dias_ate_ruptura"], 1) if calc["dias_ate_ruptura"] is not None else None,
        risco=risco, quantidade_recomendada=calc["quantidade_recomendada"],
        prazo_entrega_dias=prazo, ponto_de_pedido=calc["ponto_de_pedido"],
        desvio_demanda=round(sigma, 3), nivel_servico=nivel_servico,
    )
    db.add(rec)
    _gerar_alertas_produto(db, produto, media_dia, calc, risco, prazo)


def _gerar_alertas_produto(db: Session, produto: models.Produto, media_dia: float,
                           calc: dict, risco: models.NivelRisco, prazo: int) -> None:
    """Cria os alertas conforme as regras documentadas (docs/ARQUITETURA.md)."""
    dias = calc["dias_ate_ruptura"]

    def _add(tipo: str, sev: models.SeveridadeAlerta, msg: str):
        db.add(models.Alerta(produto_id=produto.id, tipo=tipo, severidade=sev, mensagem=msg))

    if produto.estoque_atual <= 0:
        _add("estoque_critico", models.SeveridadeAlerta.CRITICO,
             f"Produto '{produto.nome}' está com estoque zerado.")
    elif produto.estoque_atual <= produto.estoque_minimo:
        _add("estoque_baixo", models.SeveridadeAlerta.BAIXO_ESTOQUE,
             f"Produto '{produto.nome}' está abaixo do estoque mínimo "
             f"({produto.estoque_atual}/{produto.estoque_minimo}).")
    elif risco == models.NivelRisco.BAIXO and media_dia > 0:
        _add("estoque_adequado", models.SeveridadeAlerta.ADEQUADO,
             f"Produto '{produto.nome}' com estoque adequado à demanda prevista.")

    if dias is not None and dias <= max(7, prazo):
        _add("previsao_ruptura", models.SeveridadeAlerta.CRITICO,
             f"Previsão indica ruptura de '{produto.nome}' em aproximadamente {dias:.0f} dia(s); "
             f"o prazo de entrega é de {prazo} dia(s).")

    if produto.estoque_atual > 0 and produto.estoque_atual <= calc["ponto_de_pedido"] \
            and calc["quantidade_recomendada"] > 0:
        _add("ponto_de_pedido", models.SeveridadeAlerta.BAIXO_ESTOQUE,
             f"'{produto.nome}' atingiu o ponto de pedido ({produto.estoque_atual} ≤ "
             f"{calc['ponto_de_pedido']}): sugere-se pedir {calc['quantidade_recomendada']} un.")

    if media_dia == 0:
        _add("baixa_movimentacao", models.SeveridadeAlerta.BAIXA_MOVIMENTACAO,
             f"Produto '{produto.nome}' está sem vendas recentes registradas.")


def executar_pipeline_completo(db: Session, horizonte_dias: int = HORIZONTE_PADRAO_DIAS,
                               nivel_servico: float = NIVEL_SERVICO_PADRAO) -> int:
    """Executa previsão, recomendação e alertas para todos os produtos ativos."""
    vendas_df = carregar_vendas_dataframe(db)
    produtos = db.query(models.Produto).filter(models.Produto.ativo == True).all()  # noqa: E712
    for produto in produtos:
        gerar_previsoes_e_recomendacoes_produto(db, produto, vendas_df, horizonte_dias, nivel_servico)
    db.commit()
    return len(produtos)
