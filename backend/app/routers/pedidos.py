"""Pedidos de reposição: criados a partir da recomendação; o estoque só muda ao receber."""
from typing import List, Optional
from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/pedidos", tags=["Pedidos de reposição"])

@router.post("", response_model=schemas.PedidoOut, status_code=201)
def criar_pedido(dados: schemas.PedidoCreate, db: Session = Depends(get_db),
                 _=Depends(auth.obter_usuario_atual)):
    """Cria um pedido de compra (pendente). O estoque só muda quando o pedido é recebido."""
    from fastapi import HTTPException
    produto = db.query(models.Produto).get(dados.produto_id)
    if not produto or not produto.ativo:
        raise HTTPException(404, "Produto não encontrado")
    pedido = models.PedidoReposicao(
        produto_id=dados.produto_id, quantidade=dados.quantidade,
        recomendacao_id=dados.recomendacao_id, observacao=dados.observacao,
    )
    db.add(pedido); db.commit(); db.refresh(pedido)
    return pedido


@router.get("", response_model=List[schemas.PedidoOut])
def listar_pedidos(status: Optional[models.StatusPedido] = None, produto_id: Optional[int] = None,
                   db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual)):
    q = db.query(models.PedidoReposicao)
    if status:
        q = q.filter(models.PedidoReposicao.status == status)
    if produto_id:
        q = q.filter(models.PedidoReposicao.produto_id == produto_id)
    return q.order_by(models.PedidoReposicao.criado_em.desc()).limit(300).all()


@router.post("/{pedido_id}/receber", response_model=schemas.PedidoOut)
def receber_pedido(pedido_id: int, db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual)):
    """Marca o pedido como recebido e registra a ENTRADA correspondente no estoque."""
    from fastapi import HTTPException
    from datetime import datetime
    pedido = db.query(models.PedidoReposicao).get(pedido_id)
    if not pedido:
        raise HTTPException(404, "Pedido não encontrado")
    if pedido.status != models.StatusPedido.PENDENTE:
        raise HTTPException(400, f"Pedido já está '{pedido.status.value}'")
    produto = db.query(models.Produto).get(pedido.produto_id)
    produto.estoque_atual += pedido.quantidade
    db.add(models.MovimentacaoEstoque(
        produto_id=produto.id, tipo=models.TipoMovimentacao.ENTRADA,
        quantidade=pedido.quantidade, motivo=f"Recebimento do pedido #{pedido.id}",
    ))
    pedido.status = models.StatusPedido.RECEBIDO
    pedido.recebido_em = datetime.utcnow()
    db.commit(); db.refresh(pedido)
    return pedido


@router.post("/{pedido_id}/cancelar", response_model=schemas.PedidoOut)
def cancelar_pedido(pedido_id: int, db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual)):
    from fastapi import HTTPException
    pedido = db.query(models.PedidoReposicao).get(pedido_id)
    if not pedido:
        raise HTTPException(404, "Pedido não encontrado")
    if pedido.status != models.StatusPedido.PENDENTE:
        raise HTTPException(400, f"Pedido já está '{pedido.status.value}'")
    pedido.status = models.StatusPedido.CANCELADO
    db.commit(); db.refresh(pedido)
    return pedido
