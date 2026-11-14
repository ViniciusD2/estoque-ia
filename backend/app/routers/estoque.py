from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/estoque", tags=["Estoque"])


@router.post("/movimentacoes", response_model=schemas.MovimentacaoOut, status_code=201)
def registrar_movimentacao(
    dados: schemas.MovimentacaoCreate, db: Session = Depends(get_db),
    _=Depends(auth.obter_usuario_atual),
):
    """
    Registra entrada, ajuste, perda ou devolução de estoque.
    (Saídas por venda são registradas automaticamente pelo endpoint /vendas.)
    """
    produto = db.query(models.Produto).get(dados.produto_id)
    if not produto:
        raise HTTPException(404, "Produto não encontrado")

    if dados.tipo in (models.TipoMovimentacao.ENTRADA, models.TipoMovimentacao.DEVOLUCAO):
        produto.estoque_atual += dados.quantidade
    elif dados.tipo in (models.TipoMovimentacao.SAIDA, models.TipoMovimentacao.PERDA):
        if produto.estoque_atual < dados.quantidade:
            raise HTTPException(400, "Quantidade maior que o estoque disponível")
        produto.estoque_atual -= dados.quantidade
    elif dados.tipo == models.TipoMovimentacao.AJUSTE:
        # Ajuste define o estoque diretamente para o valor informado
        produto.estoque_atual = dados.quantidade

    mov = models.MovimentacaoEstoque(
        produto_id=dados.produto_id, tipo=dados.tipo,
        quantidade=dados.quantidade, motivo=dados.motivo,
    )
    db.add(mov)
    db.commit()
    db.refresh(mov)
    return mov


@router.get("/movimentacoes", response_model=List[schemas.MovimentacaoOut])
def listar_movimentacoes(
    produto_id: Optional[int] = None, db: Session = Depends(get_db),
    _=Depends(auth.obter_usuario_atual),
):
    q = db.query(models.MovimentacaoEstoque)
    if produto_id:
        q = q.filter(models.MovimentacaoEstoque.produto_id == produto_id)
    return q.order_by(models.MovimentacaoEstoque.data_hora.desc()).limit(500).all()
