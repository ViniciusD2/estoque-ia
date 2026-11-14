import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, AreaChart, Area,
} from "recharts";
import { ArrowRight, RefreshCw } from "lucide-react";
import { api, mensagemDeErro } from "../api/client";
import type { DashboardResumo, Produto, Recomendacao } from "../api/types";
import { PageHeader, Panel, KpiCard, SectionTitle, EmptyState, Alert, Button, Skeleton, Table, Th, Td } from "../components/ui";
import Badge from "../components/Badge";
import { moeda, numero, diaMes, compacto, situacaoEstoque } from "../lib/format";

const EIXO = { fontSize: 11, fill: "var(--color-faint)" };
const TOOLTIP = {
  contentStyle: {
    fontSize: 12, borderRadius: 10, border: "1px solid var(--color-line)",
    boxShadow: "0 8px 24px rgb(15 27 45 / 0.12)",
  },
  labelStyle: { color: "var(--color-muted)", marginBottom: 2 },
};

export default function Dashboard() {
  const [resumo, setResumo] = useState<DashboardResumo | null>(null);
  const [vendasDiarias, setVendasDiarias] = useState<{ data: string; total: number }[]>([]);
  const [estoqueDiario, setEstoqueDiario] = useState<{ data: string; estoque_total: number }[]>([]);
  const [produtos, setProdutos] = useState<Produto[]>([]);
  const [recomendacoes, setRecomendacoes] = useState<Recomendacao[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);

  const carregar = useCallback(async () => {
    setCarregando(true);
    setErro(null);
    try {
      const [r1, r2, r3, r4, r5] = await Promise.all([
        api.get("/dashboard/resumo"),
        api.get("/dashboard/grafico-vendas?dias=30"),
        api.get("/dashboard/grafico-estoque?dias=30"),
        api.get("/produtos"),
        api.get("/recomendacoes"),
      ]);
      setResumo(r1.data);
      setVendasDiarias(r2.data);
      setEstoqueDiario(r3.data);
      setProdutos(r4.data);
      setRecomendacoes(r5.data);
    } catch (e) {
      setErro(mensagemDeErro(e, "Não foi possível carregar o painel."));
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => { carregar(); }, [carregar]);

  // Distribuição dos produtos por situação de estoque (mesma regra do backend).
  const situacao = useMemo(() => {
    const c = { critico: 0, baixo: 0, adequado: 0 };
    for (const p of produtos) c[situacaoEstoque(p.estoque_atual, p.estoque_minimo)]++;
    return c;
  }, [produtos]);

  // Última recomendação de cada produto, do maior risco para o menor.
  const prioridades = useMemo(() => {
    const maisRecente = new Map<number, Recomendacao>();
    for (const r of recomendacoes) {
      const atual = maisRecente.get(r.produto_id);
      if (!atual || new Date(r.gerado_em) > new Date(atual.gerado_em)) maisRecente.set(r.produto_id, r);
    }
    const ordem = { alto: 0, medio: 1, baixo: 2 };
    return [...maisRecente.values()]
      .filter((r) => r.risco !== "baixo" && r.quantidade_recomendada > 0)
      .sort((a, b) => ordem[a.risco] - ordem[b.risco] || (a.dias_ate_ruptura ?? 999) - (b.dias_ate_ruptura ?? 999))
      .slice(0, 5);
  }, [recomendacoes]);

  const nomeProduto = (id: number) => produtos.find((p) => p.id === id)?.nome ?? `Produto #${id}`;

  if (carregando) return <PainelCarregando />;

  if (erro || !resumo) {
    return (
      <div>
        <PageHeader title="Painel de gestão" />
        <Alert tone="danger">{erro ?? "Não foi possível carregar o painel."}</Alert>
        <div className="mt-4">
          <Button variant="secondary" icon={<RefreshCw size={15} />} onClick={carregar}>Tentar novamente</Button>
        </div>
      </div>
    );
  }

  const total = produtos.length;
  const manchete =
    situacao.critico > 0
      ? `${situacao.critico} ${situacao.critico === 1 ? "produto sem estoque" : "produtos sem estoque"}`
      : situacao.baixo > 0
        ? `${situacao.baixo} ${situacao.baixo === 1 ? "produto abaixo" : "produtos abaixo"} do estoque mínimo`
        : "Estoque dentro do esperado";

  const segmentos = [
    { chave: "adequado", rotulo: "Adequado", valor: situacao.adequado, cor: "var(--color-ok)" },
    { chave: "baixo", rotulo: "Abaixo do mínimo", valor: situacao.baixo, cor: "var(--color-warn)" },
    { chave: "critico", rotulo: "Sem estoque", valor: situacao.critico, cor: "var(--color-danger)" },
  ];

  const maxMais = Math.max(1, ...resumo.produtos_mais_vendidos.map((p) => p.total_vendido));
  const maxMenos = Math.max(1, ...resumo.produtos_menos_vendidos.map((p) => p.total_vendido));

  return (
    <div>
      <PageHeader
        title="Painel de gestão"
        subtitle="Visão geral do estoque, das vendas e das previsões de demanda."
        actions={
          <Button variant="secondary" size="sm" icon={<RefreshCw size={14} />} onClick={carregar}>
            Atualizar
          </Button>
        }
      />

      {/* Panorama do estoque: o que exige atenção agora */}
      <Panel className="p-6 sm:p-7">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div className="min-w-0 flex-1">
            <p className="text-sm text-muted">Situação do estoque</p>
            <p className={`font-display mt-1.5 text-[2rem] font-semibold leading-tight ${
              situacao.critico > 0 ? "text-danger" : situacao.baixo > 0 ? "text-warn" : "text-ok"
            }`}>
              {manchete}
            </p>
            <p className="mt-1 text-sm text-muted">
              {total} {total === 1 ? "produto ativo" : "produtos ativos"} no cadastro.
            </p>
          </div>
          <div className="lg:text-right">
            <p className="text-sm text-muted">Valor em estoque</p>
            <p className="font-display mt-1.5 text-[2rem] font-semibold leading-tight tabular-nums text-ink">
              {moeda(resumo.valor_total_estoque)}
            </p>
            <p className="mt-1 text-sm text-muted">calculado a preço de custo</p>
          </div>
        </div>

        {total > 0 && (
          <>
            <div className="mt-7 flex h-3.5 gap-[3px]" role="img"
              aria-label={`${situacao.adequado} adequados, ${situacao.baixo} abaixo do mínimo, ${situacao.critico} sem estoque`}>
              {segmentos.filter((s) => s.valor > 0).map((s) => (
                <div
                  key={s.chave}
                  className="h-full rounded-full transition-[flex-grow] duration-500"
                  style={{ flexGrow: s.valor, flexBasis: 0, background: s.cor, minWidth: 10 }}
                />
              ))}
            </div>
            <ul className="mt-3.5 flex flex-wrap gap-x-7 gap-y-2 text-sm">
              {segmentos.map((s) => (
                <li key={s.chave} className="flex items-center gap-2 text-muted">
                  <span className="h-2.5 w-2.5 rounded-full" style={{ background: s.cor }} aria-hidden="true" />
                  <span className="font-semibold tabular-nums text-ink">{s.valor}</span> {s.rotulo.toLowerCase()}
                </li>
              ))}
            </ul>
          </>
        )}
      </Panel>

      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <KpiCard label="Vendas hoje" value={moeda(resumo.vendas_hoje)} />
        <KpiCard label="Vendas na semana" value={moeda(resumo.vendas_semana)} />
        <KpiCard label="Vendas no mês" value={moeda(resumo.vendas_mes)} tone="brand" />
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Panel className="p-5 sm:p-6">
          <SectionTitle title="Vendas diárias" hint="Faturamento dos últimos 30 dias" />
          <ResponsiveContainer width="100%" height={230}>
            <AreaChart data={vendasDiarias} margin={{ left: -8, right: 4, top: 4 }}>
              <defs>
                <linearGradient id="corVendas" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#2447d6" stopOpacity={0.25} />
                  <stop offset="100%" stopColor="#2447d6" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6eaf1" vertical={false} />
              <XAxis dataKey="data" tick={EIXO} tickFormatter={diaMes} tickLine={false} axisLine={false} minTickGap={28} />
              <YAxis tick={EIXO} width={52} tickLine={false} axisLine={false} tickFormatter={(v) => compacto(Number(v))} />
              <Tooltip {...TOOLTIP} formatter={(v) => [moeda(Number(v)), "Vendas"]} labelFormatter={(d) => diaMes(String(d))} />
              <Area type="monotone" dataKey="total" stroke="#2447d6" fill="url(#corVendas)" strokeWidth={2.25} />
            </AreaChart>
          </ResponsiveContainer>
        </Panel>

        <Panel className="p-5 sm:p-6">
          <SectionTitle title="Unidades em estoque" hint="Evolução do estoque total nos últimos 30 dias" />
          <ResponsiveContainer width="100%" height={230}>
            <LineChart data={estoqueDiario} margin={{ left: -8, right: 4, top: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e6eaf1" vertical={false} />
              <XAxis dataKey="data" tick={EIXO} tickFormatter={diaMes} tickLine={false} axisLine={false} minTickGap={28} />
              <YAxis tick={EIXO} width={52} tickLine={false} axisLine={false} tickFormatter={(v) => compacto(Number(v))} />
              <Tooltip {...TOOLTIP} formatter={(v) => [numero(Number(v)) + " un.", "Estoque"]} labelFormatter={(d) => diaMes(String(d))} />
              <Line type="monotone" dataKey="estoque_total" stroke="#3d5a85" strokeWidth={2.25} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </Panel>
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-5">
        <Panel className="lg:col-span-3">
          <div className="px-5 pt-5 sm:px-6 sm:pt-6">
            <SectionTitle
              title="Repor primeiro"
              hint="Produtos com maior risco de ruptura, segundo a previsão de demanda"
              action={
                <Link to="/previsoes" className="inline-flex shrink-0 items-center gap-1 text-sm font-medium text-brand hover:text-brand-dark">
                  Ver todos <ArrowRight size={14} />
                </Link>
              }
            />
          </div>
          {prioridades.length === 0 ? (
            <EmptyState
              title="Nenhuma reposição urgente"
              hint="Quando houver produtos com risco de ruptura, eles aparecem aqui com a quantidade sugerida de compra."
            />
          ) : (
            <Table>
              <thead>
                <tr><Th>Produto</Th><Th>Estoque</Th><Th>Acaba em</Th><Th>Risco</Th><Th align="right">Comprar</Th></tr>
              </thead>
              <tbody>
                {prioridades.map((r) => (
                  <tr key={r.id}>
                    <Td className="font-medium">{nomeProduto(r.produto_id)}</Td>
                    <Td num>{r.estoque_atual} un.</Td>
                    <Td num>{r.dias_ate_ruptura !== null ? `${numero(r.dias_ate_ruptura)} dias` : "—"}</Td>
                    <Td><Badge tone={r.risco === "alto" ? "alto" : "medio"}>{r.risco === "alto" ? "Alto" : "Médio"}</Badge></Td>
                    <Td num align="right"><span className="font-semibold text-brand">{r.quantidade_recomendada} un.</span></Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Panel>

        <Panel className="p-5 sm:p-6 lg:col-span-2">
          <SectionTitle
            title="Alertas recentes"
            action={
              <Link to="/alertas" className="inline-flex shrink-0 items-center gap-1 text-sm font-medium text-brand hover:text-brand-dark">
                Ver todos <ArrowRight size={14} />
              </Link>
            }
          />
          {resumo.alertas_recentes.length === 0 ? (
            <EmptyState title="Nenhum alerta no momento" />
          ) : (
            <ul className="divide-y divide-line-soft">
              {resumo.alertas_recentes.slice(0, 5).map((a) => (
                <li key={a.id} className="py-3 first:pt-0 last:pb-0">
                  <Badge tone={a.severidade} />
                  <p className="mt-1.5 text-sm leading-snug text-muted">{a.mensagem}</p>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <RankingBarras titulo="Mais vendidos" dica="Unidades vendidas no histórico" itens={resumo.produtos_mais_vendidos} max={maxMais} cor="var(--color-brand)" />
        <RankingBarras titulo="Menos vendidos" dica="Candidatos a promoção ou revisão de estoque" itens={resumo.produtos_menos_vendidos} max={maxMenos} cor="var(--color-faint)" />
      </div>
    </div>
  );
}

function RankingBarras({
  titulo, dica, itens, max, cor,
}: {
  titulo: string; dica: string; max: number; cor: string;
  itens: { produto_id: number; nome: string; total_vendido: number }[];
}) {
  return (
    <Panel className="p-5 sm:p-6">
      <SectionTitle title={titulo} hint={dica} />
      <ul className="space-y-3.5">
        {itens.map((p) => (
          <li key={p.produto_id}>
            <div className="mb-1.5 flex items-baseline justify-between gap-3 text-sm">
              <span className="truncate text-ink">{p.nome}</span>
              <span className="shrink-0 tabular-nums text-muted">{numero(p.total_vendido)} un.</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-line-soft">
              <div className="h-full rounded-full" style={{ width: `${(p.total_vendido / max) * 100}%`, background: cor }} />
            </div>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

function PainelCarregando() {
  return (
    <div aria-busy="true" aria-label="Carregando painel">
      <Skeleton className="mb-2 h-8 w-64" />
      <Skeleton className="mb-7 h-4 w-96 max-w-full" />
      <Skeleton className="h-44 w-full" />
      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[0, 1, 2].map((i) => <Skeleton key={i} className="h-28" />)}
      </div>
      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Skeleton className="h-72" />
        <Skeleton className="h-72" />
      </div>
    </div>
  );
}
