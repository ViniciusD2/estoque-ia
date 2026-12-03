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
| Backend / API | Python 3.10–3.13 + FastAPI + SQLAlchemy 2 |
| Banco de dados | SQLite (padrão, zero configuração) — compatível com PostgreSQL |
| Machine Learning | pandas + scikit-learn (média móvel, Regressão Linear, Random Forest), previsão multipasso sem vazamento |
| Autenticação | JWT (JSON Web Token) com dois papéis: admin / funcionário |
| Testes | Pytest (31 testes automatizados no backend) |

Consulte `docs/ARQUITETURA.md` (arquitetura, dados e pipeline de ML), `docs/EXPERIMENTO.md`
(como reproduzir os experimentos e as tabelas/figuras do artigo) e `docs/ROTEIRO_DEMONSTRACAO.md`
(demonstração ponta a ponta).

---

## 2. Como executar

**Caminho mais simples (só precisa de Python):** veja o guia ilustrado em
[`INSTALACAO.md`](INSTALACAO.md). Resumo: instale o Python 3.10–3.13 e dê duplo clique em
`iniciar-windows.bat` (Mac/Linux: `./iniciar.sh`). A interface já vem compilada em
`frontend/dist`, então não é preciso instalar Node.js.

Outras formas, também descritas em `INSTALACAO.md`:

- **Docker:** `docker compose up --build` (API em http://localhost:8000, interface em http://localhost:5173).
- **Modo desenvolvedor:** backend com `uvicorn` e frontend com `npm run dev`.

Na primeira execução, o banco é populado automaticamente com dados de demonstração
(16 produtos, 150 dias de vendas simuladas, previsões e alertas). Para voltar a esses dados,
feche o sistema, apague `backend/estoque_ia.db` e inicie de novo (necessário também após atualizar o código,
pois o esquema do banco ganhou colunas e tabelas novas).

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

31 testes cobrindo autenticação, permissões, regras de venda/estoque, ausência de
vazamento nas variáveis, previsão multipasso, seleção aninhada, fórmulas de reposição
(prazo de entrega, estoque de segurança), o ciclo completo cadastro → venda → previsão →
alerta → pedido → recebimento e a persistência após reiniciar.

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

## 5.1 Funcionalidades de reposição

- **Prazo de entrega** por produto (cadastro) → estoque de segurança por item (`z·σ·√L`) e ponto de pedido.
- **Pedidos de reposição** (`/pedidos`): criados a partir da recomendação; o estoque só sobe ao *receber* o pedido.
- **Data da venda** opcional ao registrar (permite lançar vendas de dias anteriores; futuro é recusado).
- Venda sem estoque é recusada; previsão sem vendas devolve erro claro.

## 5.2 Experimentos reproduzíveis

```bash
cd backend
pip install -r requirements-experimentos.txt   # matplotlib (scipy já vem do scikit-learn)
PYTHONPATH=. python -m experimentos.run_avaliacao && PYTHONPATH=. python -m experimentos.analisar_avaliacao
PYTHONPATH=. python -m experimentos.run_simulacao && PYTHONPATH=. python -m experimentos.analisar_simulacao
PYTHONPATH=. python -m experimentos.figuras
```
Detalhes, sementes e parâmetros em `docs/EXPERIMENTO.md`; saídas em `backend/experimentos/resultados/`.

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
│   │   │   ├── models_ml.py   # 3 modelos, multipasso, walk-forward, seleção (MAE/RMSE/MAPE/WAPE)
│   │   │   └── pipeline.py    # orquestra previsão → recomendação → alerta
│   │   ├── simulacao.py       # gerador de vendas sintéticas (usado pelo seed e pelos experimentos)
│   │   └── tests/             # testes automatizados (pytest)
│   ├── experimentos/          # scripts, tabelas brutas e figuras do artigo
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
│   ├── EXPERIMENTO.md
│   ├── ROTEIRO_DEMONSTRACAO.md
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
empresa. Isso é intencional e está documentado no próprio código-fonte, em
`docs/EXPERIMENTO.md` e no artigo, para preservar a honestidade científica do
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
