# Roteiro de demonstração ponta a ponta

Roteiro curto para a apresentação final: **arquitetura → experimento → sistema ao vivo**.

## 0. Preparação (antes de apresentar)
```bash
cd backend && rm -f estoque_ia.db        # banco conhecido (seed recria os dados de demonstração)
cd .. && python iniciar.py               # http://localhost:8000
```
Login: `admin@estoqueia.com.br` / `admin123`.

## 1. Arquitetura (2 min) — `docs/ARQUITETURA.md`
Camadas (React → FastAPI → SQLite), pipeline de previsão sem vazamento e fórmula de reposição com prazo de entrega.

## 2. Experimento (3 min) — `docs/EXPERIMENTO.md`
- Execução original tinha vazamento (23,9% **não** é desempenho válido).
- Corrigido: ganho de MAE sobre a média móvel de ~7–9% (não 16–20%).
- Seleção por produto não superou usar sempre a regressão linear.
- Simulação: o ganho operacional vem da fórmula com prazo/estoque de segurança, não da previsão.

## 3. Sistema ao vivo (5 min)
1. **Produtos → Novo produto**: cadastre "Produto Demo", estoque inicial 200, **prazo de entrega 3 dias**.
2. **Vendas → Registrar venda**: lance vendas em **dias diferentes** usando o campo *Data da venda* (ao menos ~50 dias para a avaliação completa; para a demo rápida, use um produto do seed).
3. **Estoque**: confira que a quantidade diminuiu. Tente vender mais do que há → mensagem de erro.
4. **Previsão e reposição → Gerar previsões agora**: abra a linha do produto e mostre MAE/RMSE/MAPE/WAPE de cada modelo, dias até a ruptura, risco e quantidade recomendada.
5. Use o produto **Refrigerante Cola 2L** (estoque 18): risco alto, **Criar pedido**.
6. **Alertas**: mostre o alerta e o link *Ver previsão e pedir*.
7. **Pedidos de reposição → Receber**: o estoque sobe (entrada registrada); tentar receber de novo é recusado.
8. **Relatórios**: exporte CSV/PDF.
9. **Persistência**: feche o sistema, reinicie (`python iniciar.py`) e mostre que os dados continuam.
10. **Testes**: `cd backend && pytest app/tests -v` (31 aprovados).

## Estados vazios e de erro
Banco novo sem vendas: tela de vendas mostra estado vazio; "Gerar previsões" responde "Não há vendas registradas".
