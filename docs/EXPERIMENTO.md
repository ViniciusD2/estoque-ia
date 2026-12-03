# Experimento e reprodutibilidade

Este documento descreve **como reproduzir** as tabelas e figuras do artigo.
Tudo roda com Python e usa dados **sintéticos** gerados por `backend/app/simulacao.py`
(sementes fixas). Nenhum resultado aqui vale para uma empresa real.

## Preparar o ambiente

```bash
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-experimentos.txt              # matplotlib (somente figuras)
```

Versões usadas nos resultados publicados: ver `backend/experimentos/resultados/versoes.txt`.

## Rodar os experimentos (cerca de 10 minutos em 2 núcleos)

```bash
cd backend
python -m experimentos.run_avaliacao          # Experimento 1: previsão (walk-forward)
python -m experimentos.analisar_avaliacao     # tabelas + testes estatísticos
python -m experimentos.run_simulacao          # Experimento 2: decisão de reposição
python -m experimentos.analisar_simulacao     # tabelas do Experimento 2
python -m experimentos.figuras                # figuras do artigo (PNG)
```

Os resultados vão para `backend/experimentos/resultados/` (CSV). Os arquivos
`walkforward_previsoes.csv.gz` e `simulacao_reposicao.csv` são as **tabelas brutas**.

## O que cada experimento mede

**Experimento 1 – previsão.** 160 séries de 150 dias: 5 sementes × 2 regimes
(`normal` e `baixo_volume`, este com ~7% de dias com venda zero) × 16 produtos.
Para cada série, seis origens (dias 66, 80, ..., 136), três modelos, previsão
multipasso de até 28 dias, sempre só com dados anteriores à origem.
O protocolo do sistema (seleção em origens 94 e 108, erro em 122 e 136) é
reproduzido exatamente. Também reproduz a avaliação **original** (com
vazamento) e a mesma janela com as variáveis corrigidas, para medir o efeito
da correção nos mesmos dados.

**Experimento 2 – reposição.** Mesmas vendas, cinco políticas (mínimo/máximo do
cadastro; regra estática calibrada no dia 60; reposição por previsão com média
móvel, regressão linear e Random Forest), prazos de entrega de 2, 5 e 10 dias,
dias 60 a 149. Mede nível de serviço, dias com ruptura, estoque médio, pedidos
e custo (com parâmetros de custo **ilustrativos**, descritos em `run_simulacao.py`).

## Testes estatísticos

Teste dos postos sinalizados de Wilcoxon, pareado por série, contra a média móvel
(`scipy.stats.wilcoxon`, `zero_method="wilcox"`). Pressupostos: pares independentes
e diferenças simétricas em torno da mediana. As séries da mesma semente compartilham
o calendário de promoções, e os dois regimes reaproveitam a sequência aleatória da
semente; por isso há também um teste conservador agregado por (semente, regime), com
n = 10. Intervalos de 95% por *bootstrap* percentil (10.000 reamostragens, semente fixa).

## O que NÃO foi feito

- Não há dados reais: as conclusões valem para os padrões gerados (tendência,
  fim de semana, promoções, ruído).
- Não há validação cruzada aninhada completa para a escolha de hiperparâmetros
  (os parâmetros dos modelos são fixos).
- A simulação operacional usa demanda perdida (sem pedidos em carteira) e prazo de
  entrega determinístico.
