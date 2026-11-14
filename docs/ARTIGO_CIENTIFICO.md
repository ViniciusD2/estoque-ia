# Estrutura Sugerida para o Artigo Científico / TCC

> Este documento propõe a estruturação acadêmica do projeto. Os campos
> marcados como **[a preencher pelo aluno]** dependem de decisões pessoais
> (instituição, orientador, referencial teórico específico) ou de dados que
> só existem após a execução/avaliação do sistema em condições reais —
> preenchê-los aqui de antemão seria inventar resultados, o que este
> documento explicitamente evita (ver seção 12).

## 1. Título sugerido

"Aplicação de Técnicas de Aprendizado de Máquina na Previsão de Demanda
para Auxiliar a Gestão de Estoques: desenvolvimento e avaliação de um
sistema web para pequenas e médias empresas"

## 2. Problema de pesquisa

Pequenas e médias empresas frequentemente gerenciam estoque de forma
reativa (repõem quando percebem falta), o que gera dois problemas opostos:
**ruptura de estoque** (perda de vendas, insatisfação do cliente) e
**excesso de estoque** (capital parado, risco de perdas/validade). A
pergunta de pesquisa é: técnicas de aprendizado de máquina aplicadas ao
histórico de vendas conseguem gerar previsões de demanda suficientemente
precisas para embasar decisões de reposição melhores do que uma abordagem
tradicional (ex.: média móvel simples)?

## 3. Hipótese

Modelos de aprendizado de máquina supervisionado (ex.: Random Forest), que
incorporam múltiplas variáveis (sazonalidade semanal, tendência,
defasagens temporais), produzem previsões de demanda com erro médio (MAE)
igual ou menor do que o método tradicional de média móvel, para produtos
com histórico de vendas regular.

## 4. Objetivo geral

Desenvolver e avaliar um sistema web de gestão de estoque que incorpora um
módulo de previsão de demanda baseado em aprendizado de máquina, capaz de
auxiliar a tomada de decisão sobre reposição de produtos.

## 5. Objetivos específicos

1. Modelar e implementar um banco de dados relacional para controle de
   produtos, vendas, movimentações de estoque, previsões e recomendações.
2. Implementar um módulo de previsão de demanda comparando ao menos dois
   algoritmos (neste projeto: três — Média Móvel, Regressão Linear e
   Random Forest).
3. Definir e implementar uma metodologia de avaliação de erro de previsão
   (MAE, RMSE, MAPE) com separação temporal treino/teste.
4. Implementar um motor de recomendação de reposição e de alertas
   automáticos baseado nas previsões geradas.
5. Desenvolver uma interface web que apresente essas informações de forma
   acessível a um usuário não técnico (dono/gestor de uma PME).
6. Avaliar comparativamente o desempenho dos modelos implementados.

## 6. Justificativa

A gestão de estoque é uma das áreas operacionais mais sensíveis para PMEs,
com impacto direto em fluxo de caixa e satisfação do cliente. Ferramentas
comerciais de previsão de demanda existem, mas normalmente têm custo
elevado ou complexidade que as tornam inacessíveis para pequenos negócios.
Este trabalho contribui ao demonstrar, de forma reprodutível e
open-source, como técnicas de ML relativamente simples de implementar e
explicar podem agregar valor prático a esse problema.

## 7. Fundamentação teórica — tópicos a pesquisar

**[a preencher pelo aluno, com citações da literatura]**. Sugestão de
tópicos a desenvolver na revisão bibliográfica:

- Gestão de estoque: conceitos de estoque de segurança, ponto de
  reposição, ruptura (*stockout*), giro de estoque.
- Séries temporais: sazonalidade, tendência, ruído; decomposição clássica.
- Aprendizado de máquina supervisionado aplicado à regressão.
- Métodos comparados: médias móveis como baseline; regressão linear;
  ensembles de árvores (Random Forest) — vantagens e limitações de cada um
  para dados de vendas no varejo.
- Métricas de erro de previsão: MAE, RMSE, MAPE — quando usar cada uma e
  suas limitações (ex.: MAPE é instável quando a demanda real é próxima de
  zero, problema relevante em produtos de baixo giro).
- Arquitetura de sistemas web modernos (API REST, autenticação JWT,
  separação frontend/backend).

## 8. Tecnologias utilizadas

Ver `docs/ARQUITETURA.md`. Resumo: React + TypeScript (frontend), FastAPI +
SQLAlchemy (backend), pandas + scikit-learn (Machine Learning), SQLite/
PostgreSQL (persistência), JWT (autenticação).

## 9. Metodologia de desenvolvimento

Desenvolvimento incremental por módulos funcionais (ver cronograma abaixo),
com validação de cada etapa antes de avançar para a seguinte — abordagem
próxima a um ciclo iterativo simplificado, adequada ao escopo de um TCC
individual. Uso de testes automatizados (pytest) para validar regras de
negócio críticas (atualização de estoque, controle de acesso) e o
comportamento do módulo de ML.

Cronograma sugerido de desenvolvimento (já executado neste repositório):

| Etapa | Entrega |
|---|---|
| 1 | Modelagem do banco de dados e entidades |
| 2 | API: autenticação, CRUD de produtos/categorias/fornecedores |
| 3 | API: vendas e movimentações de estoque |
| 4 | Módulo de ML: features, os 3 modelos, avaliação |
| 5 | API: previsões, recomendações, alertas |
| 6 | Frontend: dashboard, CRUDs, telas de IA |
| 7 | Relatórios e exportação |
| 8 | Testes automatizados, Docker, documentação |

## 10. Metodologia de avaliação do modelo

- **Divisão temporal** dos dados: os últimos 14 dias de cada série são
  reservados como conjunto de teste (*holdout*), nunca vistos pelo modelo
  durante o treino — abordagem correta para séries temporais, ao contrário
  de uma divisão aleatória (que causaria vazamento de dados).
- **Métricas**: MAE (erro absoluto médio, na mesma unidade da variável —
  unidades vendidas), RMSE (penaliza mais erros grandes) e MAPE (erro
  percentual, mais interpretável para comparar produtos de escalas
  diferentes, com a ressalva de instabilidade perto de zero).
- **Comparação**: os três modelos são avaliados sobre a mesma janela de
  teste para cada produto, e o de menor MAE é selecionado como "melhor
  modelo" para aquele produto especificamente — ou seja, o sistema permite
  que produtos diferentes usem modelos diferentes, conforme o padrão de
  vendas de cada um (mais ou menos sazonal, mais ou menos linear).
- **Avaliação adicional sugerida para o TCC** (a realizar pelo aluno com
  dados reais ou com o dataset simulado, comparando cenários):
  - Comparar o erro médio agregado do baseline (Média Móvel) contra os
    modelos de ML, por categoria de produto.
  - Simular o impacto de usar a recomendação do sistema versus uma
    reposição por regra fixa (ex.: sempre repor até o estoque máximo) em
    termos de dias de estoque parado vs. dias de risco de ruptura.

## 11. Resultados esperados

Espera-se que, para produtos com histórico de vendas regular e volume
razoável (dezenas de vendas por semana), o Random Forest e a Regressão
Linear apresentem MAE igual ou menor que a Média Móvel, especialmente em
produtos com sazonalidade semanal marcada (ex.: maior venda aos fins de
semana). Para produtos de baixíssimo giro, é esperado que os três métodos
apresentem desempenho semelhante, dado o pouco sinal disponível nos dados.
**Esses resultados devem ser reportados como esperados/hipotéticos até
serem de fato observados na execução do sistema** — ver seção 12.

## 12. Diferenciação obrigatória de resultados (honestidade científica)

Ao escrever o artigo final, diferencie explicitamente três categorias, não
as misture:

1. **Resultados obtidos**: números que você efetivamente observou rodando
   o sistema (ex.: "para o produto Arroz 5kg, com os dados simulados deste
   projeto, o Random Forest obteve MAE de X unidades/dia, contra Y da
   Média Móvel").
2. **Resultados simulados**: deixe claro sempre que os dados de entrada são
   sintéticos (gerados por `backend/app/seed.py`), não vendas reais de uma
   empresa. Isso não invalida a demonstração da técnica, mas limita a
   generalização das conclusões.
3. **Resultados esperados**: hipóteses ainda não testadas (ex.: "espera-se
   que, com dados reais de uma empresa, o ganho relativo do Random Forest
   seja maior em categorias com sazonalidade mais forte, como bebidas").

Nunca apresente um número da seção 11 como se fosse da seção 12(1), e
vice-versa.

## 13. Limitações

- O dataset de demonstração é sintético; validação com dados reais de uma
  empresa parceira fortaleceria significativamente as conclusões.
- O horizonte de previsão fixo (30 dias) pode não ser ideal para todos os
  perfis de produto (ex.: produtos perecíveis precisariam de horizontes
  menores).
- O sistema não modela explicitamente eventos externos (feriados,
  campanhas de marketing, condições macroeconômicas) além de um proxy
  simples de promoção.
- A avaliação de erro é feita por produto isoladamente; não há, na versão
  atual, uma métrica agregada de portfólio (ex.: erro ponderado por valor
  em estoque).

## 14. Trabalhos futuros

- Validação com dados reais de vendas de uma empresa parceira.
- Incorporar variáveis exógenas (feriados, clima, preço da concorrência).
- Testar modelos de séries temporais dedicados (ex.: ARIMA/SARIMA,
  Prophet) como comparação adicional aos modelos de regressão já
  implementados.
- Job agendado para reexecução periódica automática do pipeline de
  previsão (hoje disparado sob demanda).
- Métrica de avaliação econômica (custo de ruptura vs. custo de excesso de
  estoque) para orientar a escolha do estoque de segurança.

## 15. Referências a pesquisar

**[a preencher pelo aluno]** — sugestões de eixos de busca (não são
referências prontas, para não inventar citações inexistentes):

- Literatura de gestão de estoque e ponto de reposição (livros-texto
  clássicos de Administração de Materiais/Logística).
- Artigos sobre previsão de demanda com Machine Learning no varejo
  (buscar em bases como Google Scholar, SciELO, IEEE Xplore com termos
  como "demand forecasting machine learning retail").
- Documentação oficial: scikit-learn (User Guide de `RandomForestRegressor`
  e `LinearRegression`), pandas, FastAPI, SQLAlchemy.
- Literatura sobre métricas de previsão (MAE, RMSE, MAPE) e suas
  limitações comparativas.
