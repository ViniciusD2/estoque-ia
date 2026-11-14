FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Pasta do banco de dados (montada como volume pelo docker-compose)
RUN mkdir -p /data
ENV DATABASE_URL=sqlite:////data/estoque_ia.db

EXPOSE 8000

# Popula o banco com dados de demonstração na primeira subida (idempotente:
# o próprio seed.py detecta se já há dados e não duplica) e inicia a API.
CMD ["sh", "-c", "python -m app.seed; uvicorn app.main:app --host 0.0.0.0 --port 8000"]
