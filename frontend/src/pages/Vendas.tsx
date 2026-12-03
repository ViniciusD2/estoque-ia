import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Trash2, ShoppingCart } from "lucide-react";
import { api, mensagemDeErro } from "../api/client";
import type { Produto, Venda } from "../api/types";
import {
  PageHeader, Panel, Button, Select, Input, Field, Table, Th, Td,
  EmptyState, TableSkeleton, Modal, Alert, KpiCard,
} from "../components/ui";
import { useToast } from "../context/ToastContext";
import { moeda, dataHora } from "../lib/format";

// A API devolve no máximo as 500 vendas mais recentes.
const LIMITE_API = 500;

interface ItemCarrinho { produto_id: number; nome: string; preco: number; quantidade: number }

export default function Vendas() {
  const toast = useToast();
  const [vendas, setVendas] = useState<Venda[]>([]);
  const [produtos, setProdutos] = useState<Produto[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erroCarga, setErroCarga] = useState<string | null>(null);

  const [modalAberto, setModalAberto] = useState(false);
  const [carrinho, setCarrinho] = useState<ItemCarrinho[]>([]);
  const [produtoSelecionado, setProdutoSelecionado] = useState("");
  const [quantidade, setQuantidade] = useState("1");
  const [erro, setErro] = useState<string | null>(null);
  const [dataVenda, setDataVenda] = useState("");
  const [salvando, setSalvando] = useState(false);

  const carregar = useCallback(async () => {
    try {
      const [v, p] = await Promise.all([api.get("/vendas"), api.get("/produtos")]);
      setVendas(v.data);
      setProdutos(p.data);
      setErroCarga(null);
    } catch (e) {
      setErroCarga(mensagemDeErro(e, "Não foi possível carregar as vendas."));
    } finally {
      setCarregando(false);
    }
  }, []);
  useEffect(() => { carregar(); }, [carregar]);

  const resumo = useMemo(() => {
    const faturamento = vendas.reduce((acc, v) => acc + v.valor_total, 0);
    return { quantidade: vendas.length, faturamento, ticket: vendas.length ? faturamento / vendas.length : 0 };
  }, [vendas]);

  const nomeProduto = (id: number) => produtos.find((p) => p.id === id)?.nome ?? `Produto #${id}`;

  function resumirItens(v: Venda) {
    const nomes = v.itens.slice(0, 2).map((i) => `${nomeProduto(i.produto_id)} ×${i.quantidade}`);
    const resto = v.itens.length - nomes.length;
    return nomes.join(", ") + (resto > 0 ? ` e mais ${resto}` : "");
  }

  function abrirModal() {
    setCarrinho([]);
    setProdutoSelecionado("");
    setQuantidade("1");
    setErro(null);
    setDataVenda("");
    setModalAberto(true);
  }
  const fecharModal = useCallback(() => { setModalAberto(false); setCarrinho([]); }, []);

  function adicionarAoCarrinho() {
    const produto = produtos.find((p) => p.id === Number(produtoSelecionado));
    if (!produto) { setErro("Selecione um produto para adicionar."); return; }
    const qtd = Math.floor(Number(quantidade));
    if (!(qtd > 0)) { setErro("Informe uma quantidade maior que zero."); return; }

    const jaNoCarrinho = carrinho.find((i) => i.produto_id === produto.id)?.quantidade ?? 0;
    if (jaNoCarrinho + qtd > produto.estoque_atual) {
      setErro(`Estoque insuficiente de "${produto.nome}": ${produto.estoque_atual} un. disponíveis.`);
      return;
    }

    setErro(null);
    setCarrinho((atual) => {
      const existente = atual.find((i) => i.produto_id === produto.id);
      if (existente) {
        return atual.map((i) => (i.produto_id === produto.id ? { ...i, quantidade: i.quantidade + qtd } : i));
      }
      return [...atual, { produto_id: produto.id, nome: produto.nome, preco: produto.preco_venda, quantidade: qtd }];
    });
    setProdutoSelecionado("");
    setQuantidade("1");
  }

  const totalCarrinho = carrinho.reduce((acc, i) => acc + i.preco * i.quantidade, 0);

  async function finalizarVenda() {
    setSalvando(true);
    setErro(null);
    try {
      await api.post("/vendas", {
        itens: carrinho.map((i) => ({ produto_id: i.produto_id, quantidade: i.quantidade })),
        // Data opcional (permite lançar vendas de dias anteriores); vazio = agora.
        ...(dataVenda ? { data_hora: `${dataVenda}T12:00:00` } : {}),
      });
      setModalAberto(false);
      setCarrinho([]);
      toast.sucesso(`Venda de ${moeda(totalCarrinho)} registrada.`);
      await carregar();
    } catch (err) {
      setErro(mensagemDeErro(err, "Não foi possível registrar a venda."));
    } finally {
      setSalvando(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Vendas"
        subtitle="Registro de vendas e histórico. Cada venda baixa o estoque e alimenta a previsão de demanda."
        actions={<Button icon={<Plus size={16} />} onClick={abrirModal}>Registrar venda</Button>}
      />

      <p className="mb-4 text-sm text-muted">
        Depois de lançar vendas, acompanhe o <Link to="/estoque" className="text-brand hover:underline">estoque</Link> e gere
        as previsões em <Link to="/previsoes" className="text-brand hover:underline">Previsão e reposição</Link>;
        os <Link to="/alertas" className="text-brand hover:underline">alertas</Link> levam ao pedido de reposição.
      </p>

      {!carregando && vendas.length > 0 && (
        <div className="mb-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <KpiCard
            label="Vendas listadas"
            value={String(resumo.quantidade)}
            hint={resumo.quantidade >= LIMITE_API ? `as ${LIMITE_API} mais recentes` : undefined}
          />
          <KpiCard label="Faturamento das vendas listadas" value={moeda(resumo.faturamento)} tone="brand" />
          <KpiCard label="Ticket médio" value={moeda(resumo.ticket)} hint="valor médio por venda" />
        </div>
      )}

      <Panel>
        {carregando ? (
          <TableSkeleton />
        ) : erroCarga ? (
          <div className="p-5"><Alert tone="danger">{erroCarga}</Alert></div>
        ) : vendas.length === 0 ? (
          <EmptyState
            icon={<ShoppingCart size={20} />}
            title="Nenhuma venda registrada"
            hint="Registre a primeira venda para começar a alimentar o histórico usado pela previsão de demanda."
            action={<Button icon={<Plus size={16} />} onClick={abrirModal}>Registrar venda</Button>}
          />
        ) : (
          <Table>
            <thead>
              <tr><Th>Venda</Th><Th>Data e hora</Th><Th>Itens</Th><Th align="right">Valor total</Th></tr>
            </thead>
            <tbody>
              {vendas.map((v) => (
                <tr key={v.id} className="transition-colors hover:bg-canvas/70">
                  <Td num className="font-medium text-muted">#{v.id}</Td>
                  <Td num>{dataHora(v.data_hora)}</Td>
                  <Td className="max-w-md text-muted">{resumirItens(v)}</Td>
                  <Td num align="right" className="font-semibold">{moeda(v.valor_total)}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Panel>

      {modalAberto && (
        <Modal title="Registrar venda" onClose={fecharModal} size="lg">
          <div className="mb-4">
            <Field label="Data da venda" hint="Deixe em branco para registrar agora. Use uma data anterior para lançar vendas de outros dias.">
              <Input type="date" value={dataVenda} max={new Date().toISOString().slice(0, 10)} onChange={(e) => setDataVenda(e.target.value)} />
            </Field>
          </div>
          <div className="grid gap-3 sm:grid-cols-[1fr_6rem_auto] sm:items-end">
            <Field label="Produto">
              <Select value={produtoSelecionado} onChange={(e) => setProdutoSelecionado(e.target.value)}>
                <option value="">Selecione um produto</option>
                {produtos.map((p) => (
                  <option key={p.id} value={p.id} disabled={p.estoque_atual <= 0}>
                    {p.nome} ({p.estoque_atual <= 0 ? "sem estoque" : `${p.estoque_atual} un.`})
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Quantidade">
              <Input type="number" min="1" value={quantidade} onChange={(e) => setQuantidade(e.target.value)} />
            </Field>
            <Button variant="secondary" onClick={adicionarAoCarrinho} icon={<Plus size={15} />}>Adicionar</Button>
          </div>

          <div className="mt-5 divide-y divide-line-soft rounded-lg border border-line">
            {carrinho.length === 0 ? (
              <p className="p-5 text-center text-sm text-muted">Nenhum item adicionado ainda.</p>
            ) : (
              carrinho.map((i) => (
                <div key={i.produto_id} className="flex items-center justify-between gap-3 px-4 py-3 text-sm">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{i.nome}</p>
                    <p className="mt-0.5 text-xs tabular-nums text-muted">{i.quantidade} × {moeda(i.preco)}</p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="font-semibold tabular-nums">{moeda(i.preco * i.quantidade)}</span>
                    <button
                      onClick={() => setCarrinho((a) => a.filter((x) => x.produto_id !== i.produto_id))}
                      aria-label={`Remover ${i.nome}`}
                      className="rounded-md p-1.5 text-faint hover:bg-danger-soft hover:text-danger"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="mt-4 flex items-center justify-between rounded-lg bg-canvas px-4 py-3">
            <span className="text-sm font-medium text-muted">Total da venda</span>
            <span className="font-display text-xl font-semibold tabular-nums text-brand">{moeda(totalCarrinho)}</span>
          </div>

          {erro && <div className="mt-4"><Alert tone="danger">{erro}</Alert></div>}

          <div className="mt-5 flex justify-end gap-2">
            <Button variant="secondary" onClick={fecharModal}>Cancelar</Button>
            <Button onClick={finalizarVenda} disabled={carrinho.length === 0} loading={salvando}>
              {salvando ? "Registrando..." : "Finalizar venda"}
            </Button>
          </div>
        </Modal>
      )}
    </div>
  );
}
