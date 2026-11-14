import { useCallback, useEffect, useMemo, useState } from "react";
import { Plus, ArrowLeftRight } from "lucide-react";
import { api, mensagemDeErro } from "../api/client";
import type { Produto, Movimentacao } from "../api/types";
import {
  PageHeader, Panel, Button, Select, Input, Field, Table, Th, Td,
  EmptyState, TableSkeleton, Modal, Alert,
} from "../components/ui";
import Badge, { type BadgeTone } from "../components/Badge";
import { useToast } from "../context/ToastContext";
import { dataHora } from "../lib/format";

type Tipo = Movimentacao["tipo"];

const TIPO_LABEL: Record<Tipo, string> = {
  entrada: "Entrada", saida: "Saída", ajuste: "Ajuste", perda: "Perda", devolucao: "Devolução",
};
const TIPO_TONE: Record<Tipo, BadgeTone> = {
  entrada: "adequado", devolucao: "adequado", saida: "info", ajuste: "info", perda: "critico",
};

/** Sinal visual da quantidade: entradas somam, saídas subtraem, ajuste define o valor exato. */
function quantidadeComSinal(tipo: Tipo, q: number) {
  if (tipo === "entrada" || tipo === "devolucao") return { texto: `+${q}`, cor: "text-ok" };
  if (tipo === "saida" || tipo === "perda") return { texto: `−${q}`, cor: "text-danger" };
  return { texto: `= ${q}`, cor: "text-info" };
}

const FORM_VAZIO = { produto_id: "", tipo: "entrada", quantidade: "1", motivo: "" };

export default function Estoque() {
  const toast = useToast();
  const [movimentacoes, setMovimentacoes] = useState<Movimentacao[]>([]);
  const [produtos, setProdutos] = useState<Produto[]>([]);
  const [filtroTipo, setFiltroTipo] = useState("");
  const [carregando, setCarregando] = useState(true);
  const [erroCarga, setErroCarga] = useState<string | null>(null);

  const [modalAberto, setModalAberto] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [salvando, setSalvando] = useState(false);
  const [form, setForm] = useState(FORM_VAZIO);

  const carregar = useCallback(async () => {
    try {
      const [m, p] = await Promise.all([api.get("/estoque/movimentacoes"), api.get("/produtos")]);
      setMovimentacoes(m.data);
      setProdutos(p.data);
      setErroCarga(null);
    } catch (e) {
      setErroCarga(mensagemDeErro(e, "Não foi possível carregar as movimentações."));
    } finally {
      setCarregando(false);
    }
  }, []);
  useEffect(() => { carregar(); }, [carregar]);

  const visiveis = useMemo(
    () => movimentacoes.filter((m) => !filtroTipo || m.tipo === filtroTipo),
    [movimentacoes, filtroTipo],
  );

  const nomeProduto = (id: number) => produtos.find((p) => p.id === id)?.nome ?? `Produto #${id}`;
  const fecharModal = useCallback(() => setModalAberto(false), []);

  function abrirNovo() {
    setForm(FORM_VAZIO);
    setErro(null);
    setModalAberto(true);
  }

  async function salvar(e: React.FormEvent) {
    e.preventDefault();
    setSalvando(true);
    setErro(null);
    try {
      await api.post("/estoque/movimentacoes", {
        produto_id: Number(form.produto_id),
        tipo: form.tipo,
        quantidade: Number(form.quantidade),
        motivo: form.motivo || null,
      });
      setModalAberto(false);
      toast.sucesso("Movimentação registrada.");
      await carregar();
    } catch (err) {
      setErro(mensagemDeErro(err, "Não foi possível registrar a movimentação."));
    } finally {
      setSalvando(false);
    }
  }

  const produtoForm = produtos.find((p) => p.id === Number(form.produto_id));

  return (
    <div>
      <PageHeader
        title="Estoque"
        subtitle={
          movimentacoes.length >= 500
            ? "Entradas, saídas, ajustes, perdas e devoluções. Exibindo as 500 movimentações mais recentes."
            : "Entradas, saídas, ajustes, perdas e devoluções."
        }
        actions={<Button icon={<Plus size={16} />} onClick={abrirNovo}>Nova movimentação</Button>}
      />

      <div className="mb-4 max-w-[14rem]">
        <Select value={filtroTipo} onChange={(e) => setFiltroTipo(e.target.value)} aria-label="Filtrar por tipo">
          <option value="">Todos os tipos</option>
          {(Object.keys(TIPO_LABEL) as Tipo[]).map((t) => <option key={t} value={t}>{TIPO_LABEL[t]}</option>)}
        </Select>
      </div>

      <Panel>
        {carregando ? (
          <TableSkeleton />
        ) : erroCarga ? (
          <div className="p-5"><Alert tone="danger">{erroCarga}</Alert></div>
        ) : visiveis.length === 0 ? (
          <EmptyState
            icon={<ArrowLeftRight size={20} />}
            title="Nenhuma movimentação encontrada"
            hint={filtroTipo ? "Não há movimentações deste tipo." : "Registre entradas, saídas ou ajustes para ver o histórico aqui."}
          />
        ) : (
          <Table>
            <thead>
              <tr><Th>Data e hora</Th><Th>Produto</Th><Th>Tipo</Th><Th align="right">Quantidade</Th><Th>Motivo</Th></tr>
            </thead>
            <tbody>
              {visiveis.map((m) => {
                const q = quantidadeComSinal(m.tipo, m.quantidade);
                return (
                  <tr key={m.id} className="transition-colors hover:bg-canvas/70">
                    <Td num className="text-muted">{dataHora(m.data_hora)}</Td>
                    <Td className="font-medium">{nomeProduto(m.produto_id)}</Td>
                    <Td><Badge tone={TIPO_TONE[m.tipo]}>{TIPO_LABEL[m.tipo]}</Badge></Td>
                    <Td num align="right"><span className={`font-semibold ${q.cor}`}>{q.texto}</span></Td>
                    <Td className="text-muted">{m.motivo ?? "—"}</Td>
                  </tr>
                );
              })}
            </tbody>
          </Table>
        )}
      </Panel>

      {modalAberto && (
        <Modal title="Nova movimentação" onClose={fecharModal}>
          <form onSubmit={salvar} className="space-y-4">
            <Field label="Produto">
              <Select value={form.produto_id} onChange={(e) => setForm({ ...form, produto_id: e.target.value })} required>
                <option value="">Selecione um produto</option>
                {produtos.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
              </Select>
            </Field>
            {produtoForm && (
              <p className="-mt-2 text-xs text-muted">
                Estoque atual: <strong className="tabular-nums text-ink">{produtoForm.estoque_atual} un.</strong>
              </p>
            )}

            <div className="grid grid-cols-2 gap-3">
              <Field label="Tipo" hint={form.tipo === "ajuste" ? "Define o estoque para o valor informado." : undefined}>
                <Select value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value })}>
                  {(Object.keys(TIPO_LABEL) as Tipo[]).map((t) => <option key={t} value={t}>{TIPO_LABEL[t]}</option>)}
                </Select>
              </Field>
              <Field label={form.tipo === "ajuste" ? "Novo estoque" : "Quantidade"}>
                <Input type="number" min={form.tipo === "ajuste" ? "0" : "1"} value={form.quantidade}
                  onChange={(e) => setForm({ ...form, quantidade: e.target.value })} required />
              </Field>
            </div>

            <Field label="Motivo (opcional)">
              <Input value={form.motivo} onChange={(e) => setForm({ ...form, motivo: e.target.value })}
                placeholder="Ex.: compra de fornecedor, inventário" />
            </Field>

            {erro && <Alert tone="danger">{erro}</Alert>}

            <div className="flex justify-end gap-2 pt-1">
              <Button variant="secondary" onClick={fecharModal}>Cancelar</Button>
              <Button type="submit" loading={salvando}>{salvando ? "Salvando..." : "Registrar"}</Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
