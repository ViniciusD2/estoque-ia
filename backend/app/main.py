"""
Ponto de entrada da API - Sistema Inteligente de Gestão de Estoque.

Execução local:
    uvicorn app.main:app --reload

Documentação interativa (Swagger): http://localhost:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import auth, produtos, vendas, estoque, previsoes, dashboard, relatorios, pedidos

# Cria as tabelas automaticamente se não existirem (para demonstração/dev;
# em produção, use Alembic para migrations versionadas).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Sistema Inteligente de Gestão de Estoque com Previsão de Demanda",
    description=(
        "API do TCC: gestão de estoque com módulo de Machine Learning para "
        "previsão de demanda, recomendação de reposição e alertas automáticos."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # em produção, restrinja ao domínio do frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(produtos.router)
app.include_router(produtos.router_cat)
app.include_router(produtos.router_forn)
app.include_router(vendas.router)
app.include_router(estoque.router)
app.include_router(previsoes.router)
app.include_router(pedidos.router)
app.include_router(dashboard.router)
app.include_router(relatorios.router)


@app.get("/", tags=["Status"])
def status():
    return {"status": "online", "sistema": "Gestão de Estoque com IA - previsão de demanda"}
