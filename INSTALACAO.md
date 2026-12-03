# Como instalar e executar o Estoque IA

Este guia leva **cerca de 5 minutos** (a maior parte é a primeira instalação das bibliotecas).
Você só precisa do **Python**. Não precisa instalar Node.js, banco de dados nem Docker.

---

## Passo 1 — Instalar o Python (uma única vez)

1. Acesse https://www.python.org/downloads/ e baixe o **Python 3.12** (versões 3.10 a 3.13 também funcionam).
2. Abra o instalador. **Na primeira tela, marque a caixa "Add python.exe to PATH"** e clique em *Install Now*.
   (Esse é o erro mais comum: sem essa caixa marcada, o sistema não encontra o Python.)

Para conferir, abra o Prompt de Comando e digite `python --version`.

## Passo 2 — Descompactar o projeto

Extraia o arquivo `sistema-estoque-ia.zip` em uma pasta simples, por exemplo `C:\Projetos\sistema-estoque-ia`.
(Evite rodar de dentro do zip: extraia primeiro.)

## Passo 3 — Iniciar o sistema

**Windows:** dê **duplo clique** em `iniciar-windows.bat`.

**Mac / Linux:** abra o terminal na pasta do projeto e rode:

```bash
./iniciar.sh
```

Na **primeira vez**, ele sozinho: cria um ambiente isolado, instala as bibliotecas, cria o banco com dados de
demonstração e treina os modelos de IA. Isso leva alguns minutos e **precisa de internet**.
Nas próximas vezes, abre em poucos segundos e funciona **sem internet**.

Quando aparecer `Sistema pronto: http://localhost:5173`, o navegador abre sozinho.

- **Login administrador:** `admin@estoqueia.com.br` / `admin123`
- **Login funcionário:** `funcionario@estoqueia.com.br` / `func123`
  (na tela de login há botões que preenchem esses dados)

Para **encerrar**, feche a janela preta (ou pressione `Ctrl + C`).

> **Dica para o dia da apresentação:** rode uma vez em casa, com internet, antes de apresentar.
> Assim tudo já fica instalado e não depende da rede do local.

---

## Problemas comuns

| Sintoma | Solução |
|---|---|
| "Python não encontrado" | Reinstale o Python marcando **Add python.exe to PATH**. |
| Erro ao instalar bibliotecas | Verifique a internet. Prefira o **Python 3.12**. Em seguida, apague a pasta `backend\.venv` e inicie de novo. |
| "A porta 8000 (ou 5173) já está em uso" | O sistema já está aberto em outra janela. Feche-a e tente de novo. |
| Quero voltar aos dados originais | Feche o sistema, apague o arquivo `backend\estoque_ia.db` e inicie de novo. |
| Tela de login diz que não conectou à API | A janela preta foi fechada. Abra o `iniciar-windows.bat` novamente. |

---

## Alternativas

**Docker** (se já usa): `docker compose up --build` → interface em http://localhost:5173.

**Modo desenvolvedor** (precisa de Python e Node.js 20+):

```bash
# Terminal 1 — API
cd backend
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload

# Terminal 2 — Interface
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

Para recompilar a interface após alterar o código: `cd frontend && npm run build`
(o resultado vai para `frontend/dist`, que é o que o `iniciar.py` serve).

**Testes automatizados:** `cd backend && pytest app/tests -v` (31 testes).

---

## Roteiro de demonstração (≈ 5 minutos)

1. **Painel:** mostre a faixa de situação do estoque (1 produto sem estoque, 2 abaixo do mínimo) e a lista **"Repor primeiro"**, que vem da IA.
2. **Previsão e reposição:** clique em uma linha para abrir a **comparação dos três modelos** (média móvel, regressão linear e Random Forest) com MAE, RMSE, MAPE e WAPE, prazo de entrega, estoque de segurança e ponto de pedido. O modelo escolhido é o de menor erro nas janelas de validação. Clique em **Criar pedido** e depois, em **Pedidos de reposição**, em **Receber** para o estoque subir. Depois, **Gerar previsões agora**.
3. **Vendas → Registrar venda:** venda um produto e volte ao painel para ver o estoque baixar.
4. **Estoque → Nova movimentação:** registre uma *Perda* ou *Ajuste* e mostre a situação mudar para amarelo/vermelho.
5. **Alertas:** mostre o contador no menu e o botão *Marcar como lido*.
6. **Relatórios:** exporte um PDF e um CSV.
7. **Permissões:** saia e entre como *Funcionário*; o botão de excluir produto não aparece.

**Importante sobre os dados:** as vendas são **simuladas** (ver `backend/app/seed.py` e `docs/ARTIGO_CIENTIFICO.md`).
Os erros MAE/RMSE/MAPE refletem o comportamento dos algoritmos sobre dados sintéticos, não sobre uma empresa real.

O roteiro completo, ponta a ponta (com datas de venda anteriores e reinício do sistema), está em `docs/ROTEIRO_DEMONSTRACAO.md`.
