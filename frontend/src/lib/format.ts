/** Funções de formatação usadas em todo o sistema (padrão brasileiro). */

export const moeda = (v: number) =>
  v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

export const numero = (v: number, casas = 0) =>
  v.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });

export const dataHora = (iso: string) =>
  new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });

/** "2026-03-18" -> "18/03" (rótulo curto para eixos de gráficos). */
export const diaMes = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;

/** Valores grandes em formato compacto: 12500 -> "12,5 mil". */
export const compacto = (v: number) =>
  v.toLocaleString("pt-BR", { notation: "compact", maximumFractionDigits: 1 });

export type SituacaoEstoque = "critico" | "baixo" | "adequado";

/** Mesma regra do backend: crítico = zerado; baixo = abaixo ou igual ao mínimo. */
export function situacaoEstoque(atual: number, minimo: number): SituacaoEstoque {
  if (atual <= 0) return "critico";
  if (atual <= minimo) return "baixo";
  return "adequado";
}
