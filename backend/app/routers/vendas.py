from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/vendas", tags=["Vendas"])


@router.post("", response_model=schemas.VendaOut, status_code=201)
def registrar_venda(
    dados: schemas.VendaCreate,
    db: Session = Depends(get_db),
    usuario: models.Usuario = Depends(auth.obter_usuario_atual),
):
    """
    Registra uma venda com um ou mais itens. Para cada item:
    - valida se há estoque suficiente;
    - calcula o valor automaticamente com base no preço de venda cadastrado;
    - atualiza o estoque do produto automaticamente;
    - registra a movimentação de saída correspondente.
    Toda a operação é feita em uma única transação (tudo ou nada).
    """
    if not dados.itens:
        raise HTTPException(400, "A venda precisa ter ao menos um item")

    data_venda = dados.data_hora or datetime.utcnow()
    if data_venda.tzinfo is not None:  # normaliza para UTC sem fuso (padrão do banco)
        data_venda = data_venda.astimezone(timezone.utc).replace(tzinfo=None)
    if data_venda > datetime.utcnow() + timedelta(minutes=5):
        raise HTTPException(400, "A data da venda não pode estar no futuro")
    venda = models.Venda(usuario_id=usuario.id, data_hora=data_venda, valor_total=0.0)
    db.add(venda)
    db.flush()

    valor_total = 0.0
    for item in dados.itens:
        produto = db.query(models.Produto).get(item.produto_id)
        if not produto or not produto.ativo:
            raise HTTPException(404, f"Produto {item.produto_id} não encontrado")
        if produto.estoque_atual < item.quantidade:
            raise HTTPException(
                400,
                f"Estoque insuficiente para '{produto.nome}' "
                f"(disponível: {produto.estoque_atual}, solicitado: {item.quantidade})",
            )

        preco_unitario = produto.preco_venda
        subtotal = preco_unitario * item.quantidade
        valor_total += subtotal

        db.add(models.ItemVenda(
            venda_id=venda.id, produto_id=produto.id,
            quantidade=item.quantidade, preco_unitario=preco_unitario,
        ))

        produto.estoque_atual -= item.quantidade

        db.add(models.MovimentacaoEstoque(
            produto_id=produto.id, tipo=models.TipoMovimentacao.SAIDA,
            quantidade=item.quantidade, motivo=f"Venda #{venda.id}",
            data_hora=data_venda,
        ))

    venda.valor_total = valor_total
    db.commit()
    db.refresh(venda)
    return venda


@router.get("", response_model=List[schemas.VendaOut])
def listar_vendas(
    data_inicio: Optional[datetime] = None,
    data_fim: Optional[datetime] = None,
    produto_id: Optional[int] = None,
    db: Session = Depends(get_db),
    _=Depends(auth.obter_usuario_atual),
):
    q = db.query(models.Venda)
    if data_inicio:
        q = q.filter(models.Venda.data_hora >= data_inicio)
    if data_fim:
        q = q.filter(models.Venda.data_hora <= data_fim)
    if produto_id:
        q = q.join(models.ItemVenda).filter(models.ItemVenda.produto_id == produto_id)
    return q.order_by(models.Venda.data_hora.desc()).limit(500).all()


@router.get("/{venda_id}", response_model=schemas.VendaOut)
def obter_venda(venda_id: int, db: Session = Depends(get_db),
                 _=Depends(auth.obter_usuario_atual)):
    venda = db.query(models.Venda).get(venda_id)
    if not venda:
        raise HTTPException(404, "Venda não encontrada")
    return venda
