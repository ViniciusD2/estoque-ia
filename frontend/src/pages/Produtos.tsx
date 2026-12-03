import { useCallback, useEffect, useMemo, useState } from "react";
import { Plus, Search, Pencil, Trash2 } from "lucide-react";
import { api, mensagemDeErro } from "../api/client";
import type { Produto, Categoria, Fornecedor } from "../api/types";
import {
  PageHeader, Panel, Button, Input, Select, Field, Table, Th, Td,
  EmptyState, TableSkeleton, Modal, ConfirmDialog, Alert,
} from "../components/ui";
import StockGauge from "../components/StockGauge";
import Badge from "../components/Badge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { moeda, situacaoEstoque, type SituacaoEstoque } from "../lib/format";

interface FormState {
  id?: number;
  sku: string;
  nome: string;
  categoria_id: string;
  fornecedor_id: string;
  preco_compra: string;
  preco_venda: string;
  estoque_atual: string;
  estoque_minimo: string;
  estoque_maximo: string;
  prazo_entrega_dias: string;
}

const FORM_VAZIO: FormState = {
  sku: "", nome: "", categoria_id: "", fornecedor_id: "",
  preco_compra: "", preco_venda: "", estoque_atual: "0", estoque_minimo: "0", estoque_maximo: "0", prazo_entrega_dias: "3",
};

const FILTROS: { chave: "todos" | SituacaoEstoque; rotulo: string }[] = [
  { chave: "todos", rotulo: "Todos" },
  { chave: "critico", rotulo: "Sem estoque" },
  { chave: "baixo", rotulo: "Abaixo do mínimo" },
  { chave: "adequado", rotulo: "Adequados" },
];

export default function Produtos() {
  const { usuario } = useAuth();
  const toast = useToast();
  const [produtos, setProdutos] = useState<Produto[]>([]);
  const [categorias, setCategorias] = useState<Categoria[]>([]);
  const [fornecedores, setFornecedores] = useState<Fornecedor[]>([]);
  const [busca, setBusca] = useState("");
  const [filtro, setFiltro] = useState<"todos" | SituacaoEstoque>("todos");
  const [carregando, setCarregando] = useState(true);
  const [erroCarga, setErroCarga] = useState<string | null>(null);

  const [modalAberto, setModalAberto] = useState(false);
  const [form, setForm] = useState<FormState>(FORM_VAZIO);
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  const [excluindo, setExcluindo] = useState<Produto | null>(null);
  const [removendo, setRemovendo] = useState(false);

  const carregarProdutos = useCallback(async (termo: string) => {
    const r = await api.get("/produtos", { params: termo ? { busca: termo } : {} });
    setProdutos(r.data);
  }, []);

  // Categorias e fornecedores: carregados uma única vez.
  useEffect(() => {
    Promise.all([api.get("/categorias"), api.get("/fornecedores")])
      .then(([c, f]) => { setCategorias(c.data); setFornecedores(f.data); })
      .catch(() => { /* usados só para exibir nomes; a tabela segue funcionando */ });
  }, []);

  // Produtos: recarrega quando a busca muda (com pequeno atraso para não sobrecarregar a API).
  useEffect(() => {
    const t = setTimeout(() => {
      carregarProdutos(busca)
        .then(() => setErroCarga(null))
        .catch((e) => setErroCarga(mensagemDeErro(e, "Não foi possível carregar os produtos.")))
        .finally(() => setCarregando(false));
    }, busca ? 300 : 0);
    return () => clearTimeout(t);
  }, [busca, carregarProdutos]);

  const nomeCategoria = (id: number | null) => categorias.find((c) => c.id === id)?.nome;
  const nomeFornecedor = (id: number | null) => fornecedores.find((f) => f.id === id)?.nome;

  const contagem = useMemo(() => {
    const c = { todos: produtos.length, critico: 0, baixo: 0, adequado: 0 };
    for (const p of produtos) c[situacaoEstoque(p.estoque_atual, p.estoque_minimo)]++;
    return c;
  }, [produtos]);

  const visiveis = useMemo(
    () => produtos.filter((p) => filtro === "todos" || situacaoEstoque(p.estoque_atual, p.estoque_minimo) === filtro),
    [produtos, filtro],
  );

  function abrirNovo() {
    setForm(FORM_VAZIO);
    setErro(null);
    setModalAberto(true);
  }

  function abrirEdicao(p: Produto) {
    setForm({
      id: p.id, sku: p.sku, nome: p.nome,
      categoria_id: p.categoria_id ? String(p.categoria_id) : "",
      fornecedor_id: p.fornecedor_id ? String(p.fornecedor_id) : "",
      preco_compra: String(p.preco_compra), preco_venda: String(p.preco_venda),
      estoque_atual: String(p.estoque_atual), estoque_minimo: String(p.estoque_minimo),
      estoque_maximo: String(p.estoque_maximo),
      prazo_entrega_dias: String(p.prazo_entrega_dias ?? 3),
    });
    setErro(null);
    setModalAberto(true);
  }

  const fecharModal = useCallback(() => setModalAberto(false), []);

  async function salvar(e: React.FormEvent) {
    e.preventDefault();
    if (Number(form.estoque_maximo) < Number(form.estoque_minimo)) {
      setErro("O estoque máximo não pode ser menor que o estoque mínimo.");
      return;
    }
    setSalvando(true);
    setErro(null);
    try {
      const comum = {
        nome: form.nome,
        categoria_id: form.categoria_id ? Number(form.categoria_id) : null,
        fornecedor_id: form.fornecedor_id ? Number(form.fornecedor_id) : null,
        preco_compra: Number(form.preco_compra),
        preco_venda: Number(form.preco_venda),
        estoque_minimo: Number(form.estoque_minimo),
        estoque_maximo: Number(form.estoque_maximo),
        prazo_entrega_dias: Number(form.prazo_entrega_dias),
      };
      if (form.id) {
        await api.put(`/produtos/${form.id}`, comum);
      } else {
        await api.post("/produtos", { ...comum, sku: form.sku, estoque_atual: Number(form.estoque_atual) });
      }
      setModalAberto(false);
      toast.sucesso(form.id ? "Produto atualizado." : "Produto cadastrado.");
      await carregarProdutos(busca);
    } catch (err) {
      setErro(mensagemDeErro(err, "Não foi possível salvar o produto."));
    } finally {
      setSalvando(false);
    }
  }

  async function confirmarExclusao() {
    if (!excluindo) return;
    setRemovendo(true);
    try {
      await api.delete(`/produtos/${excluindo.id}`);
      toast.sucesso(`"${excluindo.nome}" foi excluído.`);
      setExcluindo(null);
      await carregarProdutos(busca);
    } catch (err) {
      setExcluindo(null);
      toast.erro(mensagemDeErro(err, "Não foi possível excluir. Apenas administradores podem excluir produtos."));
    } finally {
      setRemovendo(false);
    }
  }

  const set = (campo: keyof FormState) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm({ ...form, [campo]: e.target.value });

  return (
    <div>
      <PageHeader
        title="Produtos"
        subtitle="Cadastro, preços e níveis de estoque."
        actions={<Button icon={<Plus size={16} />} onClick={abrirNovo}>Novo produto</Button>}
      />

      <div className="mb-4 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="relative w-full lg:max-w-xs">
          <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
          <Input
            placeholder="Buscar por nome ou SKU"
            aria-label="Buscar produtos"
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            className="pl-9"
          />
        </div>

        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filtrar por situação">
          {FILTROS.map((f) => (
            <button
              key={f.chave}
              onClick={() => setFiltro(f.chave)}
              aria-pressed={filtro === f.chave}
              className={`rounded-full border px-3.5 py-1.5 text-sm transition-colors ${
                filtro === f.chave
                  ? "border-ink bg-ink font-medium text-white"
                  : "border-line bg-white text-muted hover:border-faint/50 hover:text-ink"
              }`}
            >
              {f.rotulo} <span className="tabular-nums opacity-60">{contagem[f.chave]}</span>
            </button>
          ))}
        </div>
      </div>

      <Panel>
        {carregando ? (
          <TableSkeleton />
        ) : erroCarga ? (
          <div className="p-5"><Alert tone="danger">{erroCarga}</Alert></div>
        ) : visiveis.length === 0 ? (
          <EmptyState
            title="Nenhum produto encontrado"
            hint={busca || filtro !== "todos" ? "Ajuste a busca ou o filtro para ver outros produtos." : "Cadastre o primeiro produto para começar."}
            action={!busca && filtro === "todos" ? <Button icon={<Plus size={16} />} onClick={abrirNovo}>Novo produto</Button> : undefined}
          />
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Produto</Th><Th>Categoria</Th><Th align="right">Preço de venda</Th>
                <Th>Nível de estoque</Th><Th>Situação</Th><Th>Fornecedor</Th><Th align="right">Ações</Th>
              </tr>
            </thead>
            <tbody>
              {visiveis.map((p) => (
                <tr key={p.id} className="transition-colors hover:bg-canvas/70">
                  <Td className="min-w-[12rem]">
                    <p className="font-medium">{p.nome}</p>
                    <p className="mt-0.5 font-mono text-xs text-faint">{p.sku}</p>
                  </Td>
                  <Td className="text-muted">{nomeCategoria(p.categoria_id) ?? "—"}</Td>
                  <Td num align="right">{moeda(p.preco_venda)}</Td>
                  <Td className="w-56"><StockGauge atual={p.estoque_atual} minimo={p.estoque_minimo} maximo={p.estoque_maximo} /></Td>
                  <Td><Badge tone={situacaoEstoque(p.estoque_atual, p.estoque_minimo)}>
                    {{ critico: "Sem estoque", baixo: "Abaixo do mínimo", adequado: "Adequado" }[situacaoEstoque(p.estoque_atual, p.estoque_minimo)]}
                  </Badge></Td>
                  <Td className="text-muted">{nomeFornecedor(p.fornecedor_id) ?? "—"}</Td>
                  <Td align="right">
                    <div className="flex justify-end gap-1">
                      <button
                        onClick={() => abrirEdicao(p)}
                        aria-label={`Editar ${p.nome}`}
                        title="Editar"
                        className="rounded-md p-2 text-faint transition-colors hover:bg-line-soft hover:text-ink"
                      >
                        <Pencil size={16} />
                      </button>
                      {usuario?.papel === "admin" && (
                        <button
                          onClick={() => setExcluindo(p)}
                          aria-label={`Excluir ${p.nome}`}
                          title="Excluir"
                          className="rounded-md p-2 text-faint transition-colors hover:bg-danger-soft hover:text-danger"
                        >
                          <Trash2 size={16} />
                        </button>
                      )}
                    </div>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Panel>

      {modalAberto && (
        <Modal title={form.id ? "Editar produto" : "Novo produto"} onClose={fecharModal} size="lg">
          <form onSubmit={salvar} className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="SKU (código)"><Input value={form.sku} disabled={!!form.id} onChange={set("sku")} required /></Field>
              <Field label="Nome do produto"><Input value={form.nome} onChange={set("nome")} required /></Field>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Categoria">
                <Select value={form.categoria_id} onChange={set("categoria_id")}>
                  <option value="">Sem categoria</option>
                  {categorias.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
                </Select>
              </Field>
              <Field label="Fornecedor">
                <Select value={form.fornecedor_id} onChange={set("fornecedor_id")}>
                  <option value="">Sem fornecedor</option>
                  {fornecedores.map((f) => <option key={f.id} value={f.id}>{f.nome}</option>)}
                </Select>
              </Field>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Preço de compra (R$)"><Input type="number" step="0.01" min="0" value={form.preco_compra} onChange={set("preco_compra")} required /></Field>
              <Field label="Preço de venda (R$)"><Input type="number" step="0.01" min="0" value={form.preco_venda} onChange={set("preco_venda")} required /></Field>
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              <Field label="Estoque atual"><Input type="number" min="0" value={form.estoque_atual} disabled={!!form.id} onChange={set("estoque_atual")} required /></Field>
              <Field label="Estoque mínimo"><Input type="number" min="0" value={form.estoque_minimo} onChange={set("estoque_minimo")} required /></Field>
              <Field label="Estoque máximo"><Input type="number" min="0" value={form.estoque_maximo} onChange={set("estoque_maximo")} required /></Field>
              <Field label="Prazo de entrega (dias)" hint="Tempo entre pedir ao fornecedor e receber. Usado no estoque de segurança e no ponto de pedido.">
                <Input type="number" min="0" max="180" value={form.prazo_entrega_dias} onChange={set("prazo_entrega_dias")} required />
              </Field>
            </div>

            {form.id && (
              <p className="text-xs text-faint">
                O estoque atual só pode ser alterado na tela Estoque (entrada, ajuste, perda...).
              </p>
            )}

            {erro && <Alert tone="danger">{erro}</Alert>}

            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" onClick={fecharModal}>Cancelar</Button>
              <Button type="submit" loading={salvando}>{salvando ? "Salvando..." : "Salvar produto"}</Button>
            </div>
          </form>
        </Modal>
      )}

      {excluindo && (
        <ConfirmDialog
          title="Excluir produto"
          message={<>Deseja excluir <strong className="text-ink">{excluindo.nome}</strong>? O produto deixará de aparecer no sistema.</>}
          confirmLabel="Excluir produto"
          loading={removendo}
          onConfirm={confirmarExclusao}
          onCancel={() => setExcluindo(null)}
        />
      )}
    </div>
  );
}
