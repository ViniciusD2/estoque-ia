"""
Configuração de conexão com o banco de dados.

Por padrão usa SQLite (arquivo local), o que permite rodar o projeto
imediatamente sem depender de um servidor PostgreSQL instalado --
ideal para demonstração acadêmica.

Para usar PostgreSQL em produção, basta definir a variável de ambiente
DATABASE_URL, por exemplo:
    postgresql+psycopg2://usuario:senha@localhost:5432/estoque_ia

O restante do código (SQLAlchemy ORM) é compatível com ambos os bancos,
já que não utilizamos nenhum recurso específico do SQLite.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./estoque_ia.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependency do FastAPI: fornece uma sessão de banco por requisição."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
