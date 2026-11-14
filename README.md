# Sistema Inteligente de Gestão de Estoque com Previsão de Demanda

Trabalho de Conclusão de Curso — Análise e Desenvolvimento de Sistemas (ADS)

Sistema web completo de gestão de estoque para pequenas e médias empresas, com um
módulo de **Machine Learning** que analisa o histórico de vendas para prever a
demanda futura de cada produto, calcular o risco de ruptura e recomendar
automaticamente a quantidade de reposição.

---

## 1. Visão geral

| Camada | Tecnologia |
|---|---|
| Frontend | React 19 + TypeScript + Vite + Tailwind CSS v4 + Recharts |
| Backend / API | Python 3.12 + FastAPI + SQLAlchemy 2 |
| Banco de dados | SQLite (padrão, zero configuração) — compatível com PostgreSQL |
| Machine Learning | pandas + scikit-learn (Regressão Linear, Random Forest) |
| Autenticação | JWT (JSON Web Token) com dois papéis: admin / funcionário |
| Testes | Pytest (16 testes automatizados no backend) |

Consulte `docs/ARQUITETURA.md` para o detalhamento da arquitetura, modelo de
dados e do pipeline de Machine Learning, e `docs/ARTIGO_CIENTIFICO.md` para a
estrutura sugerida do artigo/TCC.

---

## 2. Como executar

**Caminho mais simples (só precisa de Python):** veja o guia ilustrado em
[`INSTALACAO.md`](INSTALACAO.md). Resumo: instale o Python 3.12 e dê duplo clique em
`iniciar-windows.bat` (Mac/Linux: `./iniciar.sh`). A interface já vem compilada em
`frontend/dist`, então não é preciso instalar Node.js.

Outras formas, também descritas em `INSTALACAO.md`:

- **Docker:** `docker compose up --build` (API em http://localhost:8000, interface em http://localhost:5173).
- **Modo desenvolvedor:** backend com `uvicorn` e frontend com `npm run dev`.

Na primeira execução, o banco é populado automaticamente com dados de demonstração
(16 produtos, 150 dias de vendas simuladas, previsões e alertas).

---

## 3. Acesso

### Login de demonstração

| Papel | E-mail | Senha |
|---|---|---|
| Administrador | admin@estoqueia.com.br | admin123 |
| Funcionário | funcionario@estoqueia.com.br | func123 |

---

## 4. Rodando os testes automatizados

```bash
cd backend
pytest app/tests/ -v
```

16 testes cobrindo autenticação, permissões, regras de venda/estoque e o
módulo de Machine Learning (feature engineering, os três modelos de previsão
e a seleção automática do melhor modelo).

---

## 5. Gerando previsões manualmente

O seed já executa o pipeline uma vez. Para gerar novas previsões (por
exemplo, após registrar novas vendas), use o botão **"Gerar previsões agora"**
na tela *Previsão & Reposição*, ou chame diretamente a API:

```bash
curl -X POST "http://localhost:8000/previsoes/gerar?horizonte_dias=30" \
     -H "Authorization: Bearer SEU_TOKEN"
```

---

## 6. Estrutura de pastas

```
sistema-estoque-ia/
├── backend/
│   ├── app/
│   │   ├── main.py            # ponto de entrada da API
│   │   ├── database.py        # conexão com o banco
│   │   ├── models.py          # entidades (SQLAlchemy)
│   │   ├── schemas.py         # validação (Pydantic)
│   │   ├── auth.py            # JWT e controle de acesso
│   │   ├── seed.py            # dados de demonstração
│   │   ├── routers/           # rotas da API (produtos, vendas, estoque...)
│   │   ├── ml/                # módulo de Machine Learning
│   │   │   ├── features.py    # preparação de dados
│   │   │   ├── models_ml.py   # os 3 modelos + avaliação (MAE/RMSE/MAPE)
│   │   │   └── pipeline.py    # orquestra previsão → recomendação → alerta
│   │   └── tests/             # testes automatizados (pytest)
│   ├── requirements.txt         # faixas de versão (funciona em Python 3.10–3.13)
│   ├── requirements-travado.txt # versões exatas do desenvolvimento original
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/              # Login, Dashboard, Produtos, Vendas...
│   │   ├── components/         # Layout, Badge, StockGauge, Logo, ui.tsx (sistema de design)
│   │   ├── context/            # autenticação (JWT) e avisos (toast)
│   │   ├── lib/                # formatação (moeda, datas) e regras de situação do estoque
│   │   └── api/                # cliente HTTP e tipos TypeScript
│   ├── dist/                   # interface já compilada (usada por iniciar.py)
│   └── Dockerfile
├── docs/
│   ├── ARQUITETURA.md
│   └── ARTIGO_CIENTIFICO.md
├── iniciar.py                 # instala e executa tudo com um comando
├── iniciar-windows.bat / iniciar.sh
├── INSTALACAO.md              # guia passo a passo + roteiro de demonstração
└── docker-compose.yml
```

---

## 7. Sobre os dados de demonstração

As vendas usadas para treinar e demonstrar o módulo de previsão são
**simuladas** (`backend/app/seed.py`), com tendência, sazonalidade semanal e
ruído aleatório controlado — não representam vendas reais de nenhuma
empresa. Isso é intencional e está documentado no próprio código-fonte e em
`docs/ARTIGO_CIENTIFICO.md`, para preservar a honestidade científica do
trabalho: qualquer métrica de erro (MAE/RMSE/MAPE) apresentada reflete o
comportamento real dos algoritmos sobre esses dados sintéticos, não um
resultado validado em produção.

O seed também registra um **cenário de demonstração** no estoque atual (um lote perdido e dois
ajustes de inventário), para que o painel e os alertas tenham situações de atenção a mostrar.
Esses eventos alteram apenas o estoque atual; o histórico de vendas usado no treino dos modelos
não é modificado.

Para usar com dados reais, basta substituir o script de seed pela importação
do histórico de vendas real da empresa (mesmo formato de tabela esperado
pelo módulo `app/ml/features.py`).

---

## 8. Limitações conhecidas e próximos passos

- O login não usa refresh token (o token expira em 8h, exigindo novo login).
- Migrations são criadas automaticamente via `Base.metadata.create_all`; para
  produção, recomenda-se adotar Alembic para versionamento do esquema.
- O pipeline de previsão é executado sob demanda (botão/endpoint), não em
  segundo plano; para produção, recomenda-se um job agendado (ex.: Celery
  beat ou cron) rodando `executar_pipeline_completo` periodicamente.
- Ver `docs/ARTIGO_CIENTIFICO.md`, seção "Limitações", para as limitações do
  ponto de vista científico do experimento.
