import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Check, CheckCheck, BellOff, TrendingUp } from "lucide-react";
import { api, mensagemDeErro } from "../api/client";
import type { Alerta } from "../api/types";
import { PageHeader, Panel, EmptyState, Button, Alert, TableSkeleton } from "../components/ui";
import Badge from "../components/Badge";
import { EVENTO_ALERTAS } from "../components/Layout";
import { useToast } from "../context/ToastContext";
import { dataHora } from "../lib/format";

export default function Alertas() {
  const toast = useToast();
  const [alertas, setAlertas] = useState<Alerta[]>([]);
  const [apenasNaoLidos, setApenasNaoLidos] = useState(true);
  const [carregando, setCarregando] = useState(true);
  const [erroCarga, setErroCarga] = useState<string | null>(null);
  const [marcandoTodos, setMarcandoTodos] = useState(false);

  const carregar = useCallback(async () => {
    try {
      const resp = await api.get("/alertas", { params: { apenas_nao_lidos: apenasNaoLidos } });
      setAlertas(resp.data);
      setErroCarga(null);
    } catch (e) {
      setErroCarga(mensagemDeErro(e, "Não foi possível carregar os alertas."));
    } finally {
      setCarregando(false);
    }
  }, [apenasNaoLidos]);
  useEffect(() => { carregar(); }, [carregar]);

  async function marcarLido(id: number) {
    try {
      await api.patch(`/alertas/${id}/marcar-lido`);
      await carregar();
      window.dispatchEvent(new Event(EVENTO_ALERTAS));
    } catch (e) {
      toast.erro(mensagemDeErro(e, "Não foi possível marcar o alerta como lido."));
    }
  }

  async function marcarTodos() {
    setMarcandoTodos(true);
    try {
      await Promise.all(alertas.filter((a) => !a.lido).map((a) => api.patch(`/alertas/${a.id}/marcar-lido`)));
      toast.sucesso("Todos os alertas foram marcados como lidos.");
      await carregar();
      window.dispatchEvent(new Event(EVENTO_ALERTAS));
    } catch (e) {
      toast.erro(mensagemDeErro(e, "Não foi possível marcar todos como lidos."));
    } finally {
      setMarcandoTodos(false);
    }
  }

  const pendentes = alertas.filter((a) => !a.lido).length;

  return (
    <div>
      <PageHeader
        title="Alertas"
        subtitle="Avisos gerados automaticamente pelo motor de regras a partir das previsões."
        actions={
          pendentes > 1 ? (
            <Button variant="secondary" size="sm" icon={<CheckCheck size={15} />} loading={marcandoTodos} onClick={marcarTodos}>
              Marcar todos como lidos
            </Button>
          ) : undefined
        }
      />

      <div className="mb-4 inline-flex rounded-lg border border-line bg-white p-1" role="group" aria-label="Filtrar alertas">
        {[
          { valor: true, rotulo: "Não lidos" },
          { valor: false, rotulo: "Todos" },
        ].map((op) => (
          <button
            key={op.rotulo}
            onClick={() => { setCarregando(true); setApenasNaoLidos(op.valor); }}
            aria-pressed={apenasNaoLidos === op.valor}
            className={`rounded-md px-4 py-1.5 text-sm transition-colors ${
              apenasNaoLidos === op.valor ? "bg-ink font-medium text-white" : "text-muted hover:text-ink"
            }`}
          >
            {op.rotulo}
          </button>
        ))}
      </div>

      <Panel>
        {carregando ? (
          <TableSkeleton linhas={5} />
        ) : erroCarga ? (
          <div className="p-5"><Alert tone="danger">{erroCarga}</Alert></div>
        ) : alertas.length === 0 ? (
          <EmptyState
            icon={<BellOff size={20} />}
            title={apenasNaoLidos ? "Nenhum alerta pendente" : "Nenhum alerta encontrado"}
            hint="Os alertas aparecem depois que as previsões são geradas. Cadastre vendas e execute a previsão na tela Previsão e reposição."
          />
        ) : (
          <ul className="divide-y divide-line-soft">
            {alertas.map((a) => (
              <li key={a.id} className={`flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:gap-6 ${a.lido ? "opacity-60" : ""}`}>
                <div className="flex min-w-0 flex-col gap-2 sm:flex-row sm:items-center sm:gap-4">
                  <div className="shrink-0 sm:w-44"><Badge tone={a.severidade} /></div>
                  <div className="min-w-0">
                    <p className="text-sm text-ink">{a.mensagem}</p>
                    <p className="mt-0.5 text-xs tabular-nums text-faint">{dataHora(a.criado_em)}</p>
                  </div>
                </div>
                <div className="flex shrink-0 flex-wrap items-center gap-2">
                  {a.tipo !== "estoque_adequado" && a.tipo !== "baixa_movimentacao" && (
                    <Link to={`/previsoes?produto=${a.produto_id}`}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-brand/30 px-3 py-1.5 text-sm font-medium text-brand hover:bg-brand/5">
                      <TrendingUp size={14} /> Ver previsão e pedir
                    </Link>
                  )}
                  {!a.lido && (
                    <Button variant="secondary" size="sm" icon={<Check size={14} />} onClick={() => marcarLido(a.id)}>
                      Marcar como lido
                    </Button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  );
}
