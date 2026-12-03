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
- `produtos` → `categoria_id` → `categorias.id`; `fornecedor_id` → `fornecedores.id`; inclui `prazo_entrega_dias` (lead time)
- `vendas` → `usuario_id` → `usuarios.id`
- `itens_venda` → `venda_id` → `vendas.id`; `produto_id` → `produtos.id`
- `movimentacoes_estoque` → `produto_id` → `produtos.id`
- `previsoes` → `produto_id` → `produtos.id`
- `recomendacoes` → `produto_id` → `produtos.id`; `previsao_id` → `previsoes.id`
- `alertas` → `produto_id` → `produtos.id`
- `pedidos_reposicao` → `produto_id` → `produtos.id`; `recomendacao_id` → `recomendacoes.id` (opcional); status pendente/recebido/cancelado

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

Entrada: histórico de `itens_venda` unido com `vendas` (data). O pipeline usa
**apenas a quantidade vendida por dia** e o calendário; nenhuma informação do
próprio dia previsto entra nas variáveis (ver "Sem vazamento", abaixo).

Etapas (`app/ml/pipeline.py` → `app/ml/features.py` → `app/ml/models_ml.py`):

1. **Série diária** por produto, preenchendo dias sem venda com zero.
2. **Variáveis (sem vazamento)**: dia da semana, mês, fim de semana, médias
   móveis de 7/14/30 dias **anteriores** ao dia, vendas de 1 e 7 dias antes e
   índice de tendência. A variável "promoção" (preço do próprio dia) foi
   removida por vazar informação.
3. **Três modelos**: média móvel de 14 dias (linha de base), regressão linear
   e Random Forest (200 árvores, profundidade 6).
4. **Previsão multipasso recursiva para todos os modelos**: a partir de uma
   origem, prevê 14 dias seguidos usando só dados anteriores à origem; cada
   passo realimenta a própria previsão.
5. **Avaliação walk-forward com seleção aninhada no tempo** (séries com ≥ 90
   dias): duas janelas de VALIDAÇÃO escolhem o modelo (menor MAE) e duas
   janelas de TESTE, posteriores e disjuntas, fornecem o erro exibido
   (MAE, RMSE, MAPE e WAPE). Com histórico curto o sistema usa uma única
   janela e sinaliza `avaliacao_aninhada = false`.
6. **Previsão operacional**: o modelo escolhido, retreinado em toda a série,
   prevê `prazo de entrega + 30 dias` de forma multipasso (não é mais uma
   extrapolação constante).
7. **Reposição com prazo de entrega** (`calcular_reposicao`):

   | símbolo | significado |
   |---|---|
   | μ | demanda diária prevista (média da previsão multipasso) |
   | L | prazo de entrega do produto (cadastro), em dias |
   | R | cobertura desejada (padrão 30 dias) |
   | σ | desvio-padrão da demanda diária nos últimos 60 dias |
   | z | quantil do nível de serviço (95% → 1,645) |

   - estoque de segurança `SS = z · σ · √L` (por item, não mais 7 dias fixos);
   - ponto de pedido `PP = μ · L + SS`;
   - nível-alvo `S = demanda prevista em (L + R) dias + SS`;
   - quantidade recomendada `Q = máx(0, S − estoque atual)`;
   - dias até a ruptura `DR = estoque atual / μ`.
8. **Risco**: alto se `DR ≤ máx(7, L)`; médio se `DR ≤ máx(15, L + 7)`; baixo
   caso contrário (o estoque tem de durar mais que o prazo de entrega).
9. **Alertas** (regras determinísticas): estoque crítico (zerado), estoque
   baixo (≤ mínimo), previsão de ruptura (`DR ≤ máx(7, L)`), ponto de pedido
   atingido, estoque adequado e baixa movimentação.
10. **Pedido de reposição** (`/pedidos`): criado a partir da recomendação; o
    estoque só aumenta quando o pedido é **recebido** (gera uma `entrada`).

### Sem vazamento: como é garantido

- `tests/test_ml.py::test_features_nao_usam_o_proprio_dia` altera a venda do
  dia *t* e verifica que as variáveis de *t* não mudam.
- `test_multipasso_nao_usa_valores_futuros` altera os dados posteriores à
  origem e verifica que a previsão não muda.
- `test_features_vetorizadas_coincidem_com_versao_recursiva` garante que o
  treino e a previsão recursiva usam exatamente as mesmas variáveis.

O efeito da correção, medido nos mesmos dados, está em `docs/EXPERIMENTO.md`.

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
