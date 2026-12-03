import { useCallback, useEffect, useMemo, useState, Fragment } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Sparkles, ChevronDown, TrendingUp, Cpu, ShoppingBasket, Info } from "lucide-react";
import { api, mensagemDeErro } from "../api/client";
import type { Produto, Previsao, Recomendacao } from "../api/types";
import {
  PageHeader, Panel, Button, Table, Th, Td, EmptyState, TableSkeleton, Alert, KpiCard,
} from "../components/ui";
import Badge from "../components/Badge";
import { EVENTO_ALERTAS } from "../components/Layout";
import { useToast } from "../context/ToastContext";
import { numero } from "../lib/format";

const METODO_LABEL: Record<Previsao["metodo"], string> = {
  media_movel: "Média móvel",
  regressao_linear: "Regressão linear",
  random_forest: "Random Forest",
};

const ORDEM_METODOS: Previsao["metodo"][] = ["media_movel", "regressao_linear", "random_forest"];

const ROTULO_RISCO = { alto: "Alto", medio: "Médio", baixo: "Baixo" } as const;
const TOM_RISCO = { alto: "alto", medio: "medio", baixo: "adequado" } as const;

export default function Previsoes() {
  const toast = useToast();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [criandoPedido, setCriandoPedido] = useState<number | null>(null);
  const [produtos, setProdutos] = useState<Produto[]>([]);
  const [recomendacoes, setRecomendacoes] = useState<Recomendacao[]>([]);
  const [previsoesPorProduto, setPrevisoesPorProduto] = useState<Record<number, Previsao[]>>({});
  const [expandido, setExpandido] = useState<number | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [erroCarga, setErroCarga] = useState<string | null>(null);
  const [gerando, setGerando] = useState(false);

  const carregar = useCallback(async () => {
    try {
      const [p, r] = await Promise.all([api.get("/produtos"), api.get("/recomendacoes")]);
      setProdutos(p.data);
      // Mantém apenas a recomendação mais recente de cada produto.
      const maisRecentePorProduto = new Map<number, Recomendacao>();
      for (const rec of r.data as Recomendacao[]) {
        const atual = maisRecentePorProduto.get(rec.produto_id);
        if (!atual || new Date(rec.gerado_em) > new Date(atual.gerado_em)) {
          maisRecentePorProduto.set(rec.produto_id, rec);
        }
      }
      const ordemRisco = { alto: 0, medio: 1, baixo: 2 };
      setRecomendacoes(
        [...maisRecentePorProduto.values()].sort(
          (a, b) => ordemRisco[a.risco] - ordemRisco[b.risco] || (a.dias_ate_ruptura ?? 999) - (b.dias_ate_ruptura ?? 999),
        ),
      );
      setErroCarga(null);
    } catch (e) {
      setErroCarga(mensagemDeErro(e, "Não foi possível carregar as previsões."));
    } finally {
      setCarregando(false);
    }
  }, []);
  useEffect(() => { carregar(); }, [carregar]);
  useEffect(() => {
    const id = Number(params.get("produto"));
    if (id && !carregando) { void alternarDetalhes(id, true); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [carregando, params]);

  async function gerarPrevisoes() {
    setGerando(true);
    try {
      const resp = await api.post("/previsoes/gerar", null, { params: { horizonte_dias: 30, nivel_servico: 0.95 } });
      toast.sucesso(`Previsões geradas para ${resp.data.produtos_processados} produto(s).`);
      setPrevisoesPorProduto({}); // descarta comparações antigas
      setExpandido(null);
      await carregar();
      window.dispatchEvent(new Event(EVENTO_ALERTAS));
    } catch (e) {
      toast.erro(mensagemDeErro(e, "Não foi possível gerar as previsões."));
    } finally {
      setGerando(false);
    }
  }

  async function alternarDetalhes(produtoId: number, forcarAbrir = false) {
    if (expandido === produtoId && !forcarAbrir) { setExpandido(null); return; }
    if (expandido === produtoId && forcarAbrir) return;
    if (!previsoesPorProduto[produtoId]) {
      try {
        const resp = await api.get(`/previsoes?produto_id=${produtoId}`);
        // Uma previsão por método (as mais recentes): os 3 modelos comparados.
        const tres = (resp.data as Previsao[]).slice(0, 3)
          .sort((a, b) => ORDEM_METODOS.indexOf(a.metodo) - ORDEM_METODOS.indexOf(b.metodo));
        setPrevisoesPorProduto((atual) => ({ ...atual, [produtoId]: tres }));
      } catch (e) {
        toast.erro(mensagemDeErro(e, "Não foi possível carregar a comparação dos modelos."));
        return;
      }
    }
    setExpandido(produtoId);
  }

  async function criarPedido(r: Recomendacao) {
    setCriandoPedido(r.id);
    try {
      await api.post("/pedidos", {
        produto_id: r.produto_id, quantidade: r.quantidade_recomendada, recomendacao_id: r.id,
        observacao: `Sugerido pelo sistema (prazo de ${r.prazo_entrega_dias} dia(s))`,
      });
      toast.sucesso("Pedido de reposição criado. Ele só entra no estoque quando for recebido.");
      navigate("/pedidos");
    } catch (e) {
      toast.erro(mensagemDeErro(e, "Não foi possível criar o pedido."));
    } finally {
      setCriandoPedido(null);
    }
  }

  const resumo = useMemo(() => {
    const c = { alto: 0, medio: 0, baixo: 0 };
    let compra = 0;
    for (const r of recomendacoes) { c[r.risco]++; compra += r.quantidade_recomendada; }
    return { ...c, compra };
  }, [recomendacoes]);

  const produtoPorId = (id: number) => produtos.find((p) => p.id === id);

  return (
    <div>
      <PageHeader
        title="Previsão de demanda e reposição"
        subtitle="Três modelos de Machine Learning são comparados para cada produto: média móvel, regressão linear e Random Forest."
        actions={
          <Button icon={<Sparkles size={16} />} loading={gerando} onClick={gerarPrevisoes}>
            {gerando ? "Executando modelos..." : "Gerar previsões agora"}
          </Button>
        }
      />

      {recomendacoes.length > 0 && (
        <div className="mb-4 grid grid-cols-2 gap-4 lg:grid-cols-4">
          <KpiCard label="Risco alto" value={String(resumo.alto)} tone={resumo.alto > 0 ? "danger" : "neutral"} hint="ruptura iminente" />
          <KpiCard label="Risco médio" value={String(resumo.medio)} tone={resumo.medio > 0 ? "warn" : "neutral"} hint="acompanhar de perto" />
          <KpiCard label="Risco baixo" value={String(resumo.baixo)} hint="estoque confortável" />
          <KpiCard label="Compra sugerida" value={`${numero(resumo.compra)} un.`} tone="brand" hint="soma de todos os produtos" />
        </div>
      )}

      <Panel className="mb-4">
        <details className="group">
          <summary className="flex cursor-pointer list-none items-center gap-3 px-5 py-4 text-sm font-medium text-ink [&::-webkit-details-marker]:hidden">
            <Cpu size={18} className="text-brand" />
            Como as previsões são calculadas
            <ChevronDown size={16} className="ml-auto text-faint transition-transform group-open:rotate-180" />
          </summary>
          <div className="space-y-3 border-t border-line-soft px-5 py-4 text-sm leading-relaxed text-muted">
            <p>
              Para cada produto o sistema usa o histórico diário de vendas (dia da semana, mês, médias dos
              dias anteriores, vendas de 1 e 7 dias atrás e tendência) e compara três modelos. Cada modelo
              é testado como será usado: ele prevê 14 dias seguidos, só com dados anteriores, em quatro
              períodos diferentes. O modelo é escolhido nos dois primeiros períodos e o erro mostrado vem
              dos dois últimos, que ele não usou para ser escolhido.
            </p>
            <p>
              A quantidade recomendada cobre o <strong className="text-ink">prazo de entrega</strong> do
              produto mais 30 dias de vendas, mais um <strong className="text-ink">estoque de segurança</strong>{" "}
              (maior quando as vendas oscilam muito ou o fornecedor demora). Quando o estoque chega ao
              <strong className="text-ink"> ponto de pedido</strong>, é hora de pedir.
            </p>
            <p>
              As previsões são estimativas: o erro de cada modelo aparece na comparação e deve ser lido
              como a oscilação esperada, não como garantia.
            </p>
          </div>
        </details>
      </Panel>

      <Panel>
        {carregando ? (
          <TableSkeleton />
        ) : erroCarga ? (
          <div className="p-5"><Alert tone="danger">{erroCarga}</Alert></div>
        ) : recomendacoes.length === 0 ? (
          <EmptyState
            icon={<TrendingUp size={20} />}
            title="Nenhuma previsão gerada ainda"
            hint="Execute o pipeline de Machine Learning sobre o histórico de vendas atual para ver as recomendações de reposição."
            action={<Button icon={<Sparkles size={16} />} loading={gerando} onClick={gerarPrevisoes}>Gerar previsões agora</Button>}
          />
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Produto</Th>
                <Th align="right">Estoque</Th>
                <Th align="right">Vendas por dia</Th>
                <Th align="right">Demanda em 30 dias</Th>
                <Th align="right">Prazo</Th>
                <Th align="right">Acaba em</Th>
                <Th>Risco</Th>
                <Th align="right">Comprar</Th>
                <Th><span className="sr-only">Detalhes</span></Th>
              </tr>
            </thead>
            <tbody>
              {recomendacoes.map((r) => {
                const produto = produtoPorId(r.produto_id);
                const aberto = expandido === r.produto_id;
                return (
                  <Fragment key={r.id}>
                    <tr
                      className="cursor-pointer transition-colors hover:bg-canvas/70"
                      onClick={() => alternarDetalhes(r.produto_id)}
                    >
                      <Td>
                        <p className="font-medium">{produto?.nome ?? `Produto #${r.produto_id}`}</p>
                        <p className="mt-0.5 font-mono text-xs text-faint">{produto?.sku}</p>
                      </Td>
                      <Td num align="right">{r.estoque_atual} un.</Td>
                      <Td num align="right">{numero(r.media_vendas_dia, 1)}</Td>
                      <Td num align="right">{numero(r.demanda_prevista_periodo)} un.</Td>
                      <Td num align="right">{r.prazo_entrega_dias} d</Td>
                      <Td num align="right">{r.dias_ate_ruptura !== null ? `${numero(r.dias_ate_ruptura)} dias` : "—"}</Td>
                      <Td><Badge tone={TOM_RISCO[r.risco]}>{ROTULO_RISCO[r.risco]}</Badge></Td>
                      <Td num align="right">
                        {r.quantidade_recomendada > 0
                          ? <span className="font-semibold text-brand">{numero(r.quantidade_recomendada)} un.</span>
                          : <span className="text-faint">—</span>}
                      </Td>
                      <Td>
                        <button
                          aria-label={aberto ? "Ocultar comparação dos modelos" : "Ver comparação dos modelos"}
                          aria-expanded={aberto}
                          className="rounded-md p-1.5 text-faint hover:bg-line-soft hover:text-ink"
                        >
                          <ChevronDown size={17} className={`transition-transform ${aberto ? "rotate-180" : ""}`} />
                        </button>
                      </Td>
                    </tr>
                    {aberto && (
                      <tr>
                        <td colSpan={9} className="border-b border-line-soft bg-canvas/70 px-5 py-5">
                          <div className="mb-5 grid gap-3 rounded-lg border border-line bg-white p-4 text-sm md:grid-cols-4">
                            <div><p className="text-xs text-faint">Prazo de entrega</p><p className="font-semibold tabular-nums">{r.prazo_entrega_dias} dia(s)</p></div>
                            <div><p className="text-xs text-faint">Estoque de segurança</p><p className="font-semibold tabular-nums">{numero(r.estoque_seguranca)} un.</p></div>
                            <div><p className="text-xs text-faint">Ponto de pedido</p><p className="font-semibold tabular-nums">{numero(r.ponto_de_pedido)} un.</p>
                              <p className="text-[11px] text-faint">{r.estoque_atual <= r.ponto_de_pedido ? "estoque já está no ponto: pedir" : "ainda acima do ponto de pedido"}</p></div>
                            <div className="flex items-center md:justify-end">
                              {r.quantidade_recomendada > 0 ? (
                                <Button size="sm" icon={<ShoppingBasket size={15} />} loading={criandoPedido === r.id}
                                  onClick={() => criarPedido(r)}>Criar pedido de {numero(r.quantidade_recomendada)} un.</Button>
                              ) : <span className="text-xs text-faint">Nenhum pedido necessário agora</span>}
                            </div>
                          </div>
                          <p className="mb-3 text-sm font-medium text-ink">
                            Comparação dos modelos
                            <span className="ml-2 font-normal text-muted">menor erro é melhor</span>
                          </p>
                          <div className="grid gap-3 md:grid-cols-3">
                            {(previsoesPorProduto[r.produto_id] ?? []).map((p) => (
                              <div
                                key={p.id}
                                className={`rounded-lg border bg-white p-4 ${p.melhor_modelo ? "border-brand ring-2 ring-brand/15" : "border-line"}`}
                              >
                                <div className="flex min-h-7 items-center justify-between gap-2">
                                  <p className="text-sm font-semibold text-ink">{METODO_LABEL[p.metodo]}</p>
                                  {p.melhor_modelo && <Badge tone="info">Escolhido</Badge>}
                                </div>
                                <p className="mt-3 text-sm text-muted">
                                  Previsão para 30 dias
                                  <span className="mt-0.5 block font-display text-xl font-semibold tabular-nums text-ink">
                                    {numero(p.valor_previsto)} un.
                                  </span>
                                </p>
                                <dl className="mt-3 grid grid-cols-3 gap-2 border-t border-line-soft pt-3 text-center">
                                  {[
                                    { k: "MAE", v: p.mae !== null ? numero(p.mae, 2) : "n/d" },
                                    { k: "RMSE", v: p.rmse !== null ? numero(p.rmse, 2) : "n/d" },
                                    { k: "MAPE", v: p.mape !== null ? `${numero(p.mape, 1)}%` : "n/d" },
                                  ].map((m) => (
                                    <div key={m.k}>
                                      <dt className="text-xs text-faint">{m.k}</dt>
                                      <dd className="mt-0.5 text-sm font-semibold tabular-nums text-ink">{m.v}</dd>
                                    </div>
                                  ))}
                                </dl>
                                {p.mae !== null ? (
                                  <p className="mt-3 text-xs leading-relaxed text-muted">
                                    Em média, errou <strong className="text-ink">{numero(p.mae, 1)} un. por dia</strong>
                                    {p.wape !== null && <> (cerca de {numero(p.wape, 0)}% do que foi vendido)</>}.
                                  </p>
                                ) : (
                                  <p className="mt-3 text-xs text-muted">Histórico curto: modelo não avaliado.</p>
                                )}
                              </div>
                            ))}
                          </div>
                          {(previsoesPorProduto[r.produto_id] ?? []).every((x) => x.mae === null) ? (
                            <p className="mt-3 flex items-start gap-2 text-xs text-muted">
                              <Info size={14} className="mt-0.5 shrink-0" />
                              Há pouco histórico de vendas para avaliar os modelos; a recomendação usa a média móvel.
                            </p>
                          ) : (previsoesPorProduto[r.produto_id] ?? []).some((x) => x.mae !== null && !x.avaliacao_aninhada) && (
                            <p className="mt-3 flex items-start gap-2 text-xs text-muted">
                              <Info size={14} className="mt-0.5 shrink-0" />
                              Histórico curto: o modelo foi escolhido e avaliado no mesmo período, então o erro pode estar subestimado.
                            </p>
                          )}
                          <p className="mt-3 text-xs text-faint">
                            Acabou de vender? <Link to="/vendas" className="text-brand hover:underline">Registre as vendas</Link>{" "}
                            e gere as previsões de novo; veja também os <Link to="/alertas" className="text-brand hover:underline">alertas</Link>.
                          </p>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </Table>
        )}
      </Panel>
    </div>
  );
}
