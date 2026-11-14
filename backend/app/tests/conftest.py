import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app

# Banco de testes: SQLite em memória, isolado do banco de desenvolvimento.
# StaticPool garante que a MESMA conexão seja reutilizada entre threads,
# o que é necessário para SQLite em memória funcionar com o TestClient.
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def usuario_admin_token(client):
    client.post("/auth/registrar", json={
        "nome": "Admin Teste", "email": "admin.teste@x.com",
        "senha": "senha123", "papel": "admin",
    })
    resp = client.post("/auth/login", json={"email": "admin.teste@x.com", "senha": "senha123"})
    return resp.json()["access_token"]
