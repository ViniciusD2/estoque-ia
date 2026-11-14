"""
Pipeline de negócio que conecta o módulo de ML às regras de reposição
e alertas. É chamado sob demanda pelos endpoints /previsoes/gerar e
/recomendacoes/gerar, e também é usado pelo seed de demonstração.
"""
from __future__ import annotations
from datetime import datetime
from typing import List

import pandas as pd
from sqlalchemy.orm import Session

from app import models
from app.ml.models_ml import gerar_previsoes_produto, ResultadoPrevisao

HORIZONTE_PADRAO_DIAS = 30
DIAS_ESTOQUE_SEGURANCA = 7  # cobertura mínima desejada em dias de venda média


def carregar_vendas_dataframe(db: Session) -> pd.DataFrame:
    """Monta o DataFrame de vendas históricas usado como entrada do módulo de ML."""
    query = (
        db.query(
            models.ItemVenda.produto_id,
            models.Venda.data_hora,
            models.ItemVenda.quantidade,
            models.ItemVenda.preco_unitario,
            models.Produto.preco_venda,
        )
        .join(models.Venda, models.ItemVenda.venda_id == models.Venda.id)
        .join(models.Produto, models.ItemVenda.produto_id == models.Produto.id)
    )
    rows = query.all()
    if not rows:
        return pd.DataFrame(columns=[
            "produto_id", "data", "quantidade", "preco_unitario", "preco_venda_cadastrado"
        ])
    df = pd.DataFrame(rows, columns=[
        "produto_id", "data", "quantidade", "preco_unitario", "preco_venda_cadastrado"
    ])
    return df


def _classificar_risco(dias_ate_ruptura: float | None) -> models.NivelRisco:
    if dias_ate_ruptura is None:
        return models.NivelRisco.BAIXO
    if dias_ate_ruptura <= 7:
        return models.NivelRisco.ALTO
    if dias_ate_ruptura <= 15:
        return models.NivelRisco.MEDIO
    return models.NivelRisco.BAIXO


def gerar_previsoes_e_recomendacoes_produto(
    db: Session, produto: models.Produto, vendas_df: pd.DataFrame,
    horizonte_dias: int = HORIZONTE_PADRAO_DIAS
) -> None:
    """
    Gera previsões (3 modelos), grava no banco, calcula a recomendação
    de reposição usando o melhor modelo, e cria alertas quando aplicável.
    """
    resultados: List[ResultadoPrevisao] = gerar_previsoes_produto(vendas_df, produto.id, horizonte_dias)

    if not resultados:
        # Sem histórico de vendas suficiente: não é possível prever.
        return

    previsao_ids_por_metodo = {}
    for r in resultados:
        previsao = models.Previsao(
            produto_id=produto.id,
            metodo=r.metodo,
            horizonte_dias=horizonte_dias,
            valor_previsto=round(r.valor_previsto_periodo, 2),
            media_diaria_prevista=round(r.media_diaria_prevista, 3),
            mae=r.mae,
            rmse=r.rmse,
            mape=r.mape,
            melhor_modelo=r.melhor_modelo,
        )
        db.add(previsao)
        db.flush()  # garante previsao.id disponível
        previsao_ids_por_metodo[r.metodo] = previsao

    # Usa o melhor modelo (menor MAE) para calcular a recomendação; se nenhum
    # pôde ser avaliado (histórico curto), cai para a média móvel.
    melhor = next((r for r in resultados if r.melhor_modelo), resultados[0])
    previsao_usada = previsao_ids_por_metodo[melhor.metodo]

    media_dia = melhor.media_diaria_prevista
    estoque_seguranca = round(media_dia * DIAS_ESTOQUE_SEGURANCA)
    dias_ate_ruptura = (produto.estoque_atual / media_dia) if media_dia > 0 else None

    demanda_periodo = melhor.valor_previsto_periodo
    deficit = max(0, (demanda_periodo + estoque_seguranca) - produto.estoque_atual)
    quantidade_recomendada = round(deficit)

    risco = _classificar_risco(dias_ate_ruptura)

    recomendacao = models.Recomendacao(
        produto_id=produto.id,
        previsao_id=previsao_usada.id,
        estoque_atual=produto.estoque_atual,
        media_vendas_dia=round(media_dia, 3),
        demanda_prevista_periodo=round(demanda_periodo, 2),
        estoque_seguranca=estoque_seguranca,
        dias_ate_ruptura=round(dias_ate_ruptura, 1) if dias_ate_ruptura is not None else None,
        risco=risco,
        quantidade_recomendada=quantidade_recomendada,
    )
    db.add(recomendacao)

    _gerar_alertas_produto(db, produto, media_dia, dias_ate_ruptura, risco)


def _gerar_alertas_produto(db: Session, produto: models.Produto, media_dia: float,
                            dias_ate_ruptura: float | None, risco: models.NivelRisco) -> None:
    """Cria alertas conforme as regras definidas no escopo do sistema."""
    def _add(tipo: str, severidade: models.SeveridadeAlerta, mensagem: str):
        db.add(models.Alerta(
            produto_id=produto.id, tipo=tipo, severidade=severidade, mensagem=mensagem
        ))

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

    if dias_ate_ruptura is not None and dias_ate_ruptura <= 7:
        _add("previsao_ruptura", models.SeveridadeAlerta.CRITICO,
             f"Previsão indica ruptura de '{produto.nome}' em aproximadamente "
             f"{dias_ate_ruptura:.0f} dia(s) no ritmo atual de vendas.")

    if media_dia == 0:
        _add("baixa_movimentacao", models.SeveridadeAlerta.BAIXA_MOVIMENTACAO,
             f"Produto '{produto.nome}' está sem vendas recentes registradas.")


def executar_pipeline_completo(db: Session, horizonte_dias: int = HORIZONTE_PADRAO_DIAS) -> int:
    """Executa o pipeline de previsão/recomendação/alertas para todos os produtos ativos."""
    vendas_df = carregar_vendas_dataframe(db)
    produtos = db.query(models.Produto).filter(models.Produto.ativo == True).all()  # noqa: E712

    processados = 0
    for produto in produtos:
        gerar_previsoes_e_recomendacoes_produto(db, produto, vendas_df, horizonte_dias)
        processados += 1

    db.commit()
    return processados
