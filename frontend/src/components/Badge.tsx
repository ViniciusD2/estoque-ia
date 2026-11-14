import type { ReactNode } from "react";

export type BadgeTone =
  | "critico" | "baixo" | "adequado" | "medio" | "alto"
  | "info" | "tendencia_alta" | "baixa_movimentacao";

const TONES: Record<BadgeTone, string> = {
  critico: "bg-danger-soft text-danger",
  alto: "bg-danger-soft text-danger",
  baixo: "bg-warn-soft text-warn",
  medio: "bg-warn-soft text-warn",
  tendencia_alta: "bg-warn-soft text-warn",
  baixa_movimentacao: "bg-info-soft text-info",
  info: "bg-info-soft text-info",
  adequado: "bg-ok-soft text-ok",
};

const LABELS: Record<BadgeTone, string> = {
  critico: "Crítico",
  alto: "Risco alto",
  baixo: "Estoque baixo",
  medio: "Risco médio",
  tendencia_alta: "Tendência de alta",
  baixa_movimentacao: "Baixa movimentação",
  info: "Info",
  adequado: "Adequado",
};

/** Etiqueta de status. Sem `children`, usa o rótulo padrão do tom. */
export default function Badge({ tone, children }: { tone: BadgeTone; children?: ReactNode }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-medium ${TONES[tone] ?? TONES.info}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden="true" />
      {children ?? LABELS[tone]}
    </span>
  );
}
