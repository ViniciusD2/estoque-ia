from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas, auth
from app.ml import pipeline

router = APIRouter(tags=["Inteligência Artificial"])


@router.post("/previsoes/gerar")
def gerar_previsoes(
    horizonte_dias: int = Query(30, ge=7, le=90, description="Período de cobertura (dias)"),
    nivel_servico: float = Query(0.95, ge=0.5, le=0.999, description="Nível de serviço alvo"),
    db: Session = Depends(get_db),
    _=Depends(auth.obter_usuario_atual),
):
    """
    Dispara o pipeline de Machine Learning: para cada produto ativo,
    treina/avalia os 3 modelos (média móvel, regressão linear, random
    forest), grava as previsões, calcula a recomendação de reposição
    usando o melhor modelo e gera os alertas correspondentes.
    """
    if db.query(models.Venda).count() == 0:
        from fastapi import HTTPException
        raise HTTPException(400, "Não há vendas registradas: a previsão precisa de histórico.")
    total = pipeline.executar_pipeline_completo(db, horizonte_dias, nivel_servico)
    return {"mensagem": "Pipeline de previsão executado com sucesso", "produtos_processados": total}


@router.get("/previsoes", response_model=List[schemas.PrevisaoOut])
def listar_previsoes(
    produto_id: Optional[int] = None, apenas_melhor_modelo: bool = False,
    db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual),
):
    q = db.query(models.Previsao)
    if produto_id:
        q = q.filter(models.Previsao.produto_id == produto_id)
    if apenas_melhor_modelo:
        q = q.filter(models.Previsao.melhor_modelo == True)  # noqa: E712
    return q.order_by(models.Previsao.gerado_em.desc()).limit(500).all()


@router.get("/recomendacoes", response_model=List[schemas.RecomendacaoOut])
def listar_recomendacoes(
    produto_id: Optional[int] = None, risco: Optional[models.NivelRisco] = None,
    db: Session = Depends(get_db), _=Depends(auth.obter_usuario_atual),
):
    q = db.query(models.Recomendacao)
    if produto_id:
        q = q.filter(models.Recomendacao.produto_id == produto_id)
    if risco:
        q = q.filter(models.Recomendacao.risco == risco)
    return q.order_by(models.Recomendacao.gerado_em.desc()).limit(500).all()


@router.get("/alertas", response_model=List[schemas.AlertaOut])
def listar_alertas(
    apenas_nao_lidos: bool = False, db: Session = Depends(get_db),
    _=Depends(auth.obter_usuario_atual),
):
    q = db.query(models.Alerta)
    if apenas_nao_lidos:
        q = q.filter(models.Alerta.lido == False)  # noqa: E712
    return q.order_by(models.Alerta.criado_em.desc()).limit(200).all()


@router.patch("/alertas/{alerta_id}/marcar-lido", response_model=schemas.AlertaOut)
def marcar_alerta_lido(alerta_id: int, db: Session = Depends(get_db),
                        _=Depends(auth.obter_usuario_atual)):
    alerta = db.query(models.Alerta).get(alerta_id)
    if not alerta:
        from fastapi import HTTPException
        raise HTTPException(404, "Alerta não encontrado")
    alerta.lido = True
    db.commit()
    db.refresh(alerta)
    return alerta

