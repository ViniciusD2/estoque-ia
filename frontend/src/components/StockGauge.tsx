import { situacaoEstoque } from "../lib/format";

interface StockGaugeProps {
  atual: number;
  minimo: number;
  maximo: number;
}

const COR = {
  critico: "var(--color-danger)",
  baixo: "var(--color-warn)",
  adequado: "var(--color-ok)",
};

/**
 * Medidor de estoque estilo "indicador de tanque": mostra o nível atual
 * em relação ao máximo, com um marcador no estoque mínimo. A cor indica a
 * situação (verde = adequado, âmbar = abaixo do mínimo, vermelho = zerado).
 * É o elemento visual de assinatura do sistema.
 */
export default function StockGauge({ atual, minimo, maximo }: StockGaugeProps) {
  const teto = Math.max(maximo, atual, minimo, 1);
  const pctAtual = Math.min(100, (atual / teto) * 100);
  const pctMinimo = Math.min(100, (minimo / teto) * 100);
  const situacao = situacaoEstoque(atual, minimo);

  return (
    <div className="w-full min-w-[150px]">
      <div className="mb-1.5 flex items-baseline justify-between gap-2 text-xs">
        <span className="font-semibold tabular-nums text-ink">
          {atual} <span className="font-normal text-muted">un.</span>
        </span>
        <span className="tabular-nums text-faint">mín. {minimo}</span>
      </div>
      <div
        className="gauge-track"
        role="meter"
        aria-valuemin={0}
        aria-valuemax={teto}
        aria-valuenow={atual}
        aria-label={`Estoque: ${atual} de ${maximo}`}
      >
        <div className="gauge-fill" style={{ width: `${pctAtual}%`, background: COR[situacao] }} />
        <div className="gauge-tick" style={{ left: `${pctMinimo}%` }} title={`Estoque mínimo: ${minimo}`} />
      </div>
    </div>
  );
}
