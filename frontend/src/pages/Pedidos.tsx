import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { PackageCheck, XCircle, ClipboardList } from "lucide-react";
import { api, mensagemDeErro } from "../api/client";
import type { Pedido, Produto } from "../api/types";
import { PageHeader, Panel, Button, Table, Th, Td, EmptyState, TableSkeleton, Alert } from "../components/ui";
import Badge from "../components/Badge";
import { useToast } from "../context/ToastContext";
import { dataHora, numero } from "../lib/format";

const ROTULO = { pendente: "Aguardando entrega", recebido: "Recebido", cancelado: "Cancelado" } as const;
const TOM = { pendente: "medio", recebido: "adequado", cancelado: "baixa_movimentacao" } as const;

export default function Pedidos() {
  const toast = useToast();
  const [pedidos, setPedidos] = useState<Pedido[]>([]);
  const [produtos, setProdutos] = useState<Produto[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erroCarga, setErroCarga] = useState<string | null>(null);
  const [acao, setAcao] = useState<number | null>(null);

  const carregar = useCallback(async () => {
    try {
      const [pd, pr] = await Promise.all([api.get("/pedidos"), api.get("/produtos")]);
      setPedidos(pd.data); setProdutos(pr.data); setErroCarga(null);
    } catch (e) {
      setErroCarga(mensagemDeErro(e, "Não foi possível carregar os pedidos."));
    } finally {
      setCarregando(false);
    }
  }, []);
  useEffect(() => { carregar(); }, [carregar]);

  const nome = useMemo(() => new Map(produtos.map((p) => [p.id, p])), [produtos]);
  const pendentes = pedidos.filter((p) => p.status === "pendente").length;

  async function executar(id: number, tipo: "receber" | "cancelar") {
    setAcao(id);
    try {
      await api.post(`/pedidos/${id}/${tipo}`);
      toast.sucesso(tipo === "receber" ? "Pedido recebido: a entrada foi registrada no estoque." : "Pedido cancelado.");
      await carregar();
    } catch (e) {
      toast.erro(mensagemDeErro(e, "Não foi possível atualizar o pedido."));
    } finally {
      setAcao(null);
    }
  }

  return (
    <div>
      <PageHeader
        title="Pedidos de reposição"
        subtitle="Pedidos feitos ao fornecedor. O estoque só aumenta quando você marca o pedido como recebido."
        actions={<Link to="/previsoes" className="text-sm font-medium text-brand hover:underline">Ver recomendações →</Link>}
      />
      {pendentes > 0 && <div className="mb-4"><Alert tone="info">{pendentes} pedido(s) aguardando entrega.</Alert></div>}
      <Panel>
        {carregando ? <TableSkeleton /> : erroCarga ? (
          <div className="p-5"><Alert tone="danger">{erroCarga}</Alert></div>
        ) : pedidos.length === 0 ? (
          <EmptyState
            icon={<ClipboardList size={20} />}
            title="Nenhum pedido de reposição"
            hint="Abra um produto em Previsão e reposição (ou siga um alerta) e use “Criar pedido”."
            action={<Link to="/previsoes" className="text-sm font-medium text-brand hover:underline">Ir para Previsão e reposição</Link>}
          />
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Pedido</Th><Th>Produto</Th><Th align="right">Quantidade</Th>
                <Th>Situação</Th><Th>Criado em</Th><Th><span className="sr-only">Ações</span></Th>
              </tr>
            </thead>
            <tbody>
              {pedidos.map((p) => (
                <tr key={p.id}>
                  <Td num>#{p.id}</Td>
                  <Td>
                    <p className="font-medium">{nome.get(p.produto_id)?.nome ?? `Produto #${p.produto_id}`}</p>
                    {p.observacao && <p className="mt-0.5 text-xs text-faint">{p.observacao}</p>}
                  </Td>
                  <Td num align="right">{numero(p.quantidade)} un.</Td>
                  <Td><Badge tone={TOM[p.status]}>{ROTULO[p.status]}</Badge></Td>
                  <Td num>{dataHora(p.criado_em)}</Td>
                  <Td>
                    {p.status === "pendente" && (
                      <div className="flex justify-end gap-2">
                        <Button size="sm" icon={<PackageCheck size={14} />} loading={acao === p.id} onClick={() => executar(p.id, "receber")}>Receber</Button>
                        <Button size="sm" variant="secondary" icon={<XCircle size={14} />} disabled={acao === p.id} onClick={() => executar(p.id, "cancelar")}>Cancelar</Button>
                      </div>
                    )}
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Panel>
    </div>
  );
}
