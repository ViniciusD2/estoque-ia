import csv
import io
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas

from app.database import get_db
from app import models, auth

router = APIRouter(prefix="/relatorios", tags=["Relatórios"])


def _csv_response(linhas: list[list], cabecalho: list[str], nome_arquivo: str):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(cabecalho)
    writer.writerows(linhas)
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={nome_arquivo}"},
    )


def _pdf_response(titulo: str, cabecalho: list[str], linhas: list[list], nome_arquivo: str):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    largura, altura = A4
    y = altura - 2 * cm

    c.setFont("Helvetica-Bold", 14)
    c.drawString(2 * cm, y, titulo)
    y -= 0.6 * cm
    c.setFont("Helvetica", 8)
    c.drawString(2 * cm, y, f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    y -= 1 * cm

    c.setFont("Helvetica-Bold", 9)
    x_positions = [2 * cm + i * 4 * cm for i in range(len(cabecalho))]
    for x, col in zip(x_positions, cabecalho):
        c.drawString(x, y, str(col))
    y -= 0.5 * cm
    c.setFont("Helvetica", 8)

    for linha in linhas:
        if y < 2 * cm:
            c.showPage()
            y = altura - 2 * cm
            c.setFont("Helvetica", 8)
        for x, val in zip(x_positions, linha):
            c.drawString(x, y, str(val)[:30])
        y -= 0.45 * cm

    c.save()
    buffer.seek(0)
    return StreamingResponse(
        buffer, media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={nome_arquivo}"},
    )


@router.get("/vendas")
def relatorio_vendas(
    formato: Literal["json", "csv", "pdf"] = Query("json"),
    dias: int = 30,
    db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual),
):
    inicio = datetime.utcnow() - timedelta(days=dias)
    vendas = (
        db.query(models.Venda)
        .filter(models.Venda.data_hora >= inicio)
        .order_by(models.Venda.data_hora.desc())
        .all()
    )
    linhas = [[v.id, v.data_hora.strftime("%d/%m/%Y %H:%M"), f"R$ {v.valor_total:.2f}",
               len(v.itens)] for v in vendas]
    cabecalho = ["ID Venda", "Data/Hora", "Valor Total", "Qtd. Itens"]

    if formato == "csv":
        return _csv_response(linhas, cabecalho, "relatorio_vendas.csv")
    if formato == "pdf":
        return _pdf_response("Relatório de Vendas", cabecalho, linhas, "relatorio_vendas.pdf")
    return [{"id": v.id, "data_hora": v.data_hora, "valor_total": v.valor_total,
              "qtd_itens": len(v.itens)} for v in vendas]


@router.get("/estoque")
def relatorio_estoque(
    formato: Literal["json", "csv", "pdf"] = Query("json"),
    db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual),
):
    produtos = db.query(models.Produto).filter(models.Produto.ativo == True).all()  # noqa: E712
    linhas = [[p.sku, p.nome, p.estoque_atual, p.estoque_minimo, p.estoque_maximo,
               f"R$ {p.estoque_atual * p.preco_compra:.2f}"] for p in produtos]
    cabecalho = ["SKU", "Produto", "Estoque Atual", "Mínimo", "Máximo", "Valor em Estoque"]

    if formato == "csv":
        return _csv_response(linhas, cabecalho, "relatorio_estoque.csv")
    if formato == "pdf":
        return _pdf_response("Relatório de Estoque", cabecalho, linhas, "relatorio_estoque.pdf")
    return [{"sku": p.sku, "nome": p.nome, "estoque_atual": p.estoque_atual,
              "estoque_minimo": p.estoque_minimo, "estoque_maximo": p.estoque_maximo,
              "valor_estoque": round(p.estoque_atual * p.preco_compra, 2)} for p in produtos]


@router.get("/produtos-mais-vendidos")
def relatorio_mais_vendidos(
    formato: Literal["json", "csv", "pdf"] = Query("json"),
    limite: int = 10,
    db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual),
):
    ranking = (
        db.query(
            models.Produto.sku, models.Produto.nome,
            func.coalesce(func.sum(models.ItemVenda.quantidade), 0).label("total_vendido"),
        )
        .outerjoin(models.ItemVenda, models.ItemVenda.produto_id == models.Produto.id)
        .filter(models.Produto.ativo == True)  # noqa: E712
        .group_by(models.Produto.id)
        .order_by(func.sum(models.ItemVenda.quantidade).desc())
        .limit(limite)
        .all()
    )
    linhas = [[r.sku, r.nome, int(r.total_vendido)] for r in ranking]
    cabecalho = ["SKU", "Produto", "Total Vendido"]

    if formato == "csv":
        return _csv_response(linhas, cabecalho, "produtos_mais_vendidos.csv")
    if formato == "pdf":
        return _pdf_response("Produtos Mais Vendidos", cabecalho, linhas, "produtos_mais_vendidos.pdf")
    return [{"sku": r.sku, "nome": r.nome, "total_vendido": int(r.total_vendido)} for r in ranking]


@router.get("/recomendacoes-reposicao")
def relatorio_recomendacoes(
    formato: Literal["json", "csv", "pdf"] = Query("json"),
    db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual),
):
    """Relatório com a recomendação de reposição mais recente de cada produto."""
    subquery = (
        db.query(
            models.Recomendacao.produto_id,
            func.max(models.Recomendacao.gerado_em).label("max_data"),
        ).group_by(models.Recomendacao.produto_id).subquery()
    )
    recs = (
        db.query(models.Recomendacao)
        .join(subquery, (models.Recomendacao.produto_id == subquery.c.produto_id) &
              (models.Recomendacao.gerado_em == subquery.c.max_data))
        .all()
    )
    linhas = [[r.produto.sku, r.produto.nome, r.estoque_atual, round(r.media_vendas_dia, 1),
               round(r.demanda_prevista_periodo, 1), r.risco.value, r.quantidade_recomendada]
              for r in recs]
    cabecalho = ["SKU", "Produto", "Estoque Atual", "Média Vendas/Dia",
                 "Demanda Prevista", "Risco", "Qtd. Recomendada"]

    if formato == "csv":
        return _csv_response(linhas, cabecalho, "recomendacoes_reposicao.csv")
    if formato == "pdf":
        return _pdf_response("Recomendações de Reposição", cabecalho, linhas,
                              "recomendacoes_reposicao.pdf")
    return [{"sku": r.produto.sku, "nome": r.produto.nome, "estoque_atual": r.estoque_atual,
              "media_vendas_dia": r.media_vendas_dia, "demanda_prevista": r.demanda_prevista_periodo,
              "risco": r.risco.value, "quantidade_recomendada": r.quantidade_recomendada}
             for r in recs]
