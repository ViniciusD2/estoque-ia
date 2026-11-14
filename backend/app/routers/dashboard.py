from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/resumo", response_model=schemas.DashboardResumo)
def resumo(db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual)):
    agora = datetime.utcnow()
    inicio_hoje = agora.replace(hour=0, minute=0, second=0, microsecond=0)
    inicio_semana = inicio_hoje - timedelta(days=inicio_hoje.weekday())
    inicio_mes = inicio_hoje.replace(day=1)

    produtos = db.query(models.Produto).filter(models.Produto.ativo == True).all()  # noqa: E712
    total_produtos = len(produtos)
    valor_total_estoque = sum(p.estoque_atual * p.preco_compra for p in produtos)
    produtos_estoque_baixo = sum(
        1 for p in produtos if 0 < p.estoque_atual <= p.estoque_minimo
    )
    produtos_criticos = sum(1 for p in produtos if p.estoque_atual <= 0)

    def soma_vendas_desde(data_inicio):
        total = (
            db.query(func.coalesce(func.sum(models.Venda.valor_total), 0.0))
            .filter(models.Venda.data_hora >= data_inicio)
            .scalar()
        )
        return float(total or 0)

    vendas_hoje = soma_vendas_desde(inicio_hoje)
    vendas_semana = soma_vendas_desde(inicio_semana)
    vendas_mes = soma_vendas_desde(inicio_mes)

    ranking = (
        db.query(
            models.Produto.id, models.Produto.nome,
            func.coalesce(func.sum(models.ItemVenda.quantidade), 0).label("total_vendido"),
        )
        .outerjoin(models.ItemVenda, models.ItemVenda.produto_id == models.Produto.id)
        .filter(models.Produto.ativo == True)  # noqa: E712
        .group_by(models.Produto.id)
        .all()
    )
    ranking_ordenado = sorted(ranking, key=lambda r: r.total_vendido, reverse=True)
    mais_vendidos = [
        {"produto_id": r.id, "nome": r.nome, "total_vendido": int(r.total_vendido)}
        for r in ranking_ordenado[:5]
    ]
    menos_vendidos = [
        {"produto_id": r.id, "nome": r.nome, "total_vendido": int(r.total_vendido)}
        for r in ranking_ordenado[-5:][::-1]
    ]

    alertas_recentes = (
        db.query(models.Alerta).order_by(models.Alerta.criado_em.desc()).limit(10).all()
    )

    return schemas.DashboardResumo(
        total_produtos=total_produtos,
        valor_total_estoque=round(valor_total_estoque, 2),
        produtos_estoque_baixo=produtos_estoque_baixo,
        produtos_criticos=produtos_criticos,
        vendas_hoje=round(vendas_hoje, 2),
        vendas_semana=round(vendas_semana, 2),
        vendas_mes=round(vendas_mes, 2),
        produtos_mais_vendidos=mais_vendidos,
        produtos_menos_vendidos=menos_vendidos,
        alertas_recentes=alertas_recentes,
    )


@router.get("/grafico-vendas")
def grafico_vendas(dias: int = 30, db: Session = Depends(get_db),
                    _=Depends(auth.obter_usuario_atual)):
    """Série diária de vendas (valor total) para os últimos N dias, para o gráfico do dashboard."""
    inicio = datetime.utcnow() - timedelta(days=dias)
    resultado = (
        db.query(
            func.date(models.Venda.data_hora).label("data"),
            func.sum(models.Venda.valor_total).label("total"),
        )
        .filter(models.Venda.data_hora >= inicio)
        .group_by(func.date(models.Venda.data_hora))
        .order_by(func.date(models.Venda.data_hora))
        .all()
    )
    return [{"data": str(r.data), "total": float(r.total)} for r in resultado]


@router.get("/grafico-estoque")
def grafico_estoque(dias: int = 30, db: Session = Depends(get_db),
                     _=Depends(auth.obter_usuario_atual)):
    """Evolução do estoque total (soma de todas as movimentações acumuladas) por dia."""
    inicio = datetime.utcnow() - timedelta(days=dias)
    movs = (
        db.query(models.MovimentacaoEstoque)
        .filter(models.MovimentacaoEstoque.data_hora >= inicio)
        .order_by(models.MovimentacaoEstoque.data_hora)
        .all()
    )
    entradas = {models.TipoMovimentacao.ENTRADA, models.TipoMovimentacao.DEVOLUCAO}
    saidas = {models.TipoMovimentacao.SAIDA, models.TipoMovimentacao.PERDA}

    por_dia = {}
    for m in movs:
        dia = m.data_hora.date().isoformat()
        delta = m.quantidade if m.tipo in entradas else (-m.quantidade if m.tipo in saidas else 0)
        por_dia[dia] = por_dia.get(dia, 0) + delta

    saldo_atual_total = sum(
        p.estoque_atual for p in db.query(models.Produto).filter(models.Produto.ativo == True)  # noqa: E712
    )
    # Reconstrói o saldo histórico "andando para trás" a partir do saldo atual
    dias_ordenados = sorted(por_dia.keys())
    saldo = saldo_atual_total
    saldos_por_dia = {}
    for dia in reversed(dias_ordenados):
        saldos_por_dia[dia] = saldo
        saldo -= por_dia[dia]

    return [{"data": d, "estoque_total": saldos_por_dia[d]} for d in dias_ordenados]
