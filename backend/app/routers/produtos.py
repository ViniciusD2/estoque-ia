from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List

from app.database import get_db
from app import models, schemas, auth

router = APIRouter(prefix="/produtos", tags=["Produtos"])
router_cat = APIRouter(prefix="/categorias", tags=["Categorias"])
router_forn = APIRouter(prefix="/fornecedores", tags=["Fornecedores"])


# ---------- Produtos ----------
@router.get("", response_model=List[schemas.ProdutoOut])
def listar_produtos(
    busca: Optional[str] = Query(None, description="Busca por nome ou SKU"),
    categoria_id: Optional[int] = None,
    apenas_ativos: bool = True,
    db: Session = Depends(get_db),
    _=Depends(auth.obter_usuario_atual),
):
    q = db.query(models.Produto)
    if apenas_ativos:
        q = q.filter(models.Produto.ativo == True)  # noqa: E712
    if categoria_id:
        q = q.filter(models.Produto.categoria_id == categoria_id)
    if busca:
        like = f"%{busca}%"
        q = q.filter((models.Produto.nome.ilike(like)) | (models.Produto.sku.ilike(like)))
    return q.order_by(models.Produto.nome).all()


@router.get("/{produto_id}", response_model=schemas.ProdutoOut)
def obter_produto(produto_id: int, db: Session = Depends(get_db),
                   _=Depends(auth.obter_usuario_atual)):
    produto = db.query(models.Produto).get(produto_id)
    if not produto:
        raise HTTPException(404, "Produto não encontrado")
    return produto


@router.post("", response_model=schemas.ProdutoOut, status_code=201)
def criar_produto(dados: schemas.ProdutoCreate, db: Session = Depends(get_db),
                   _=Depends(auth.obter_usuario_atual)):
    if db.query(models.Produto).filter(models.Produto.sku == dados.sku).first():
        raise HTTPException(400, "SKU já cadastrado")
    produto = models.Produto(**dados.model_dump())
    db.add(produto)
    db.commit()
    db.refresh(produto)
    return produto


@router.put("/{produto_id}", response_model=schemas.ProdutoOut)
def atualizar_produto(produto_id: int, dados: schemas.ProdutoUpdate,
                       db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual)):
    produto = db.query(models.Produto).get(produto_id)
    if not produto:
        raise HTTPException(404, "Produto não encontrado")
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(produto, campo, valor)
    db.commit()
    db.refresh(produto)
    return produto


@router.delete("/{produto_id}", status_code=204)
def excluir_produto(produto_id: int, db: Session = Depends(get_db),
                     _=Depends(auth.exigir_admin)):
    produto = db.query(models.Produto).get(produto_id)
    if not produto:
        raise HTTPException(404, "Produto não encontrado")
    # Exclusão lógica (soft delete) para preservar histórico de vendas/estoque
    produto.ativo = False
    db.commit()
    return None


# ---------- Categorias ----------
@router_cat.get("", response_model=List[schemas.CategoriaOut])
def listar_categorias(db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual)):
    return db.query(models.Categoria).order_by(models.Categoria.nome).all()


@router_cat.post("", response_model=schemas.CategoriaOut, status_code=201)
def criar_categoria(dados: schemas.CategoriaCreate, db: Session = Depends(get_db),
                     _=Depends(auth.obter_usuario_atual)):
    categoria = models.Categoria(**dados.model_dump())
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria


# ---------- Fornecedores ----------
@router_forn.get("", response_model=List[schemas.FornecedorOut])
def listar_fornecedores(db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual)):
    return db.query(models.Fornecedor).order_by(models.Fornecedor.nome).all()


@router_forn.post("", response_model=schemas.FornecedorOut, status_code=201)
def criar_fornecedor(dados: schemas.FornecedorCreate, db: Session = Depends(get_db),
                      _=Depends(auth.obter_usuario_atual)):
    fornecedor = models.Fornecedor(**dados.model_dump())
    db.add(fornecedor)
    db.commit()
    db.refresh(fornecedor)
    return fornecedor
