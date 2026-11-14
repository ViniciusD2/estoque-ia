# Arquitetura do Sistema

## 1. Visão em camadas

```
Frontend (React + TypeScript)
        │  REST / JSON (fetch via axios, JWT no header Authorization)
        ▼
API (FastAPI)
  routers/  → validação de entrada (Pydantic) e regras de exposição HTTP
  auth.py   → autenticação JWT e controle de acesso por papel
        │
        ▼
Camada de dados (SQLAlchemy ORM)
  models.py → entidades e relacionamentos
        │
        ▼
Banco de dados (SQLite em desenvolvimento / PostgreSQL-compatível)
        │
        ▼
Módulo de Machine Learning (app/ml/)
  features.py  → transforma vendas brutas em série temporal + features
  models_ml.py → treina e avalia 3 modelos de previsão
  pipeline.py  → orquestra previsão → recomendação de reposição → alertas
```

O módulo de ML não é um serviço separado: é acionado sob demanda pela própria
API (endpoint `POST /previsoes/gerar`), o que simplifica a operação para o
contexto de uma PME e evita a complexidade de um serviço distribuído
adicional — decisão justificada pelo volume de dados esperado (previsão por
produto, não em tempo real).

## 2. Modelo de dados

Entidades principais e relacionamentos (chave estrangeira → chave primária):

- `usuarios` — autenticação e papel (admin/funcionário)
- `categorias`, `fornecedores` — dimensões de apoio
- `produtos` → `categoria_id` → `categorias.id`; `fornecedor_id` → `fornecedores.id`
- `vendas` → `usuario_id` → `usuarios.id`
- `itens_venda` → `venda_id` → `vendas.id`; `produto_id` → `produtos.id`
- `movimentacoes_estoque` → `produto_id` → `produtos.id`
- `previsoes` → `produto_id` → `produtos.id`
- `recomendacoes` → `produto_id` → `produtos.id`; `previsao_id` → `previsoes.id`
- `alertas` → `produto_id` → `produtos.id`

Todas as chaves estrangeiras têm integridade referencial garantida pelo ORM;
os relacionamentos "um-para-muitos" (ex.: um produto tem muitas
movimentações) são mapeados via `relationship()` no SQLAlchemy.

## 3. Fluxo de uma venda

1. Frontend envia `POST /vendas` com a lista de itens (produto + quantidade).
2. A API valida se há estoque suficiente para **cada** item antes de
   confirmar a transação (tudo ou nada).
3. Para cada item: calcula o subtotal com o preço de venda cadastrado,
   decrementa `produtos.estoque_atual`, e registra uma
   `movimentacoes_estoque` do tipo `saida`.
4. A venda e todos os seus itens são persistidos em uma única transação.

## 4. Pipeline de Machine Learning

Entrada: histórico de `itens_venda` unido com `vendas` (data) e `produtos`
(preço de venda cadastrado, para detectar promoções).

Etapas (`app/ml/pipeline.py` → `app/ml/features.py` → `app/ml/models_ml.py`):

1. **Construção da série diária** por produto, preenchendo dias sem venda
   com quantidade zero (essencial para uma série temporal correta).
2. **Feature engineering**: dia da semana, mês, indicador de fim de semana,
   médias móveis (7/14/30 dias), defasagens (*lags* de 1 e 7 dias), índice
   de tendência (posição sequencial no tempo) e indicador de promoção
   (proxy: preço praticado abaixo do preço de venda cadastrado).
3. **Treino e avaliação de 3 modelos**, com separação **temporal** (não
   aleatória) entre treino e teste, para evitar vazamento de dados:
   - **Média Móvel** (baseline ingênuo, previsão *walk-forward*);
   - **Regressão Linear** (`sklearn.linear_model.LinearRegression`);
   - **Random Forest** (`sklearn.ensemble.RandomForestRegressor`,
     200 árvores, profundidade máxima 6).
4. **Métricas de avaliação**: MAE, RMSE e MAPE (o MAPE ignora dias com
   venda real igual a zero, para evitar divisão por zero).
5. **Seleção do melhor modelo**: o de menor MAE é marcado como
   `melhor_modelo = true` e usado para calcular a recomendação de reposição.
6. **Recomendação de reposição**: quantidade recomendada = demanda prevista
   no horizonte + estoque de segurança (7 dias de venda média) − estoque
   atual (nunca negativa).
7. **Classificação de risco**: com base em "dias até a ruptura" no ritmo
   atual de vendas (≤ 7 dias = alto, ≤ 15 dias = médio, acima = baixo).
8. **Geração de alertas**: regras determinísticas aplicadas sobre o
   resultado (estoque crítico, estoque baixo, previsão de ruptura,
   baixa movimentação, estoque adequado).

## 5. Segurança

- Senhas armazenadas com hash bcrypt (nunca em texto puro).
- Autenticação via JWT assinado (HS256), com expiração de 8 horas.
- Controle de acesso por papel: exclusão de produtos restrita a
  administradores (`Depends(auth.exigir_admin)`).
- Validação de entrada em todas as rotas via Pydantic (tipos, valores
  mínimos, formato de e-mail etc.).
- CORS configurado (liberado para todas as origens apenas para fins de
  demonstração — em produção deve ser restrito ao domínio do frontend).

## 6. Por que SQLite por padrão?

Para que o sistema possa ser clonado e executado imediatamente por um
avaliador/professor sem precisar instalar e configurar um servidor
PostgreSQL. O código de acesso a dados usa exclusivamente recursos padrão
do SQLAlchemy ORM (sem SQL nativo específico de um banco), portanto a troca
para PostgreSQL é feita apenas ajustando a variável de ambiente
`DATABASE_URL` — nenhuma alteração de código é necessária.
