import { useEffect, useRef, type ReactNode, type InputHTMLAttributes, type SelectHTMLAttributes } from "react";
import { Loader2, X, Inbox, AlertTriangle, CheckCircle2, Info } from "lucide-react";

/* ------------------------------------------------------------------ */
/* Estrutura de página                                                 */
/* ------------------------------------------------------------------ */

export function PageHeader({
  title, subtitle, actions,
}: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-7 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        <h1 className="text-[1.65rem] font-semibold leading-tight text-ink">{title}</h1>
        {subtitle && <p className="mt-1 max-w-2xl text-sm text-muted">{subtitle}</p>}
      </div>
      {actions && <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function Panel({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`rounded-xl border border-line bg-panel shadow-[var(--shadow-panel)] ${className}`}>
      {children}
    </div>
  );
}

export function SectionTitle({
  title, hint, action,
}: { title: string; hint?: string; action?: ReactNode }) {
  return (
    <div className="mb-4 flex items-start justify-between gap-3">
      <div>
        <h2 className="text-base font-semibold text-ink">{title}</h2>
        {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
      </div>
      {action}
    </div>
  );
}

export function KpiCard({
  label, value, hint, tone = "neutral",
}: { label: string; value: string; hint?: string; tone?: "neutral" | "brand" | "warn" | "danger" }) {
  const toneColor = {
    neutral: "text-ink",
    brand: "text-brand",
    warn: "text-warn",
    danger: "text-danger",
  }[tone];

  return (
    <Panel className="p-5">
      <p className="text-sm text-muted">{label}</p>
      <p className={`font-display mt-2 text-[1.75rem] font-semibold leading-none tabular-nums ${toneColor}`}>
        {value}
      </p>
      {hint && <p className="mt-2 text-xs text-faint">{hint}</p>}
    </Panel>
  );
}

/* ------------------------------------------------------------------ */
/* Tabelas                                                             */
/* ------------------------------------------------------------------ */

export function Table({ children }: { children: ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse">{children}</table>
    </div>
  );
}

export function Th({ children, align = "left" }: { children?: ReactNode; align?: "left" | "right" }) {
  return (
    <th
      className={`whitespace-nowrap border-b border-line bg-canvas/60 px-4 py-3 text-xs font-semibold text-muted first:rounded-tl-xl last:rounded-tr-xl ${
        align === "right" ? "text-right" : "text-left"
      }`}
    >
      {children}
    </th>
  );
}

export function Td({
  children, num = false, align = "left", className = "",
}: { children?: ReactNode; num?: boolean; align?: "left" | "right"; className?: string }) {
  return (
    <td
      className={`border-b border-line-soft px-4 py-3.5 align-middle text-sm text-ink ${
        num ? "tabular-nums" : ""
      } ${align === "right" ? "text-right" : ""} ${className}`}
    >
      {children}
    </td>
  );
}

/* ------------------------------------------------------------------ */
/* Botões e formulários                                                */
/* ------------------------------------------------------------------ */

type ButtonProps = {
  children: ReactNode;
  onClick?: () => void;
  variant?: "primary" | "secondary" | "danger" | "ghost";
  size?: "md" | "sm";
  type?: "button" | "submit";
  disabled?: boolean;
  loading?: boolean;
  icon?: ReactNode;
  className?: string;
};

export function Button({
  children, onClick, variant = "primary", size = "md", type = "button",
  disabled, loading, icon, className = "",
}: ButtonProps) {
  const styles = {
    primary: "bg-brand text-white shadow-sm hover:bg-brand-dark",
    secondary: "border border-line bg-white text-ink hover:border-faint/50 hover:bg-canvas",
    danger: "bg-danger text-white shadow-sm hover:brightness-90",
    ghost: "text-muted hover:bg-line-soft hover:text-ink",
  }[variant];
  const sizes = { md: "h-10 px-4 text-sm", sm: "h-8 px-3 text-xs" }[size];

  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-lg font-medium whitespace-nowrap transition-colors disabled:cursor-not-allowed disabled:opacity-55 ${sizes} ${styles} ${className}`}
    >
      {loading ? <Loader2 size={15} className="animate-spin" /> : icon}
      {children}
    </button>
  );
}

const CAMPO =
  "w-full rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition-shadow placeholder:text-faint/70 focus:border-brand focus:ring-2 focus:ring-brand/20 disabled:bg-canvas disabled:text-faint";

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  const { className = "", ...resto } = props;
  return <input {...resto} className={`${CAMPO} h-10 ${className}`} />;
}

export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  const { className = "", ...resto } = props;
  return <select {...resto} className={`${CAMPO} h-10 ${className}`} />;
}

export function Field({
  label, hint, children, className = "",
}: { label: string; hint?: string; children: ReactNode; className?: string }) {
  return (
    <label className={`block ${className}`}>
      <span className="mb-1.5 block text-xs font-medium text-muted">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-[11px] text-faint">{hint}</span>}
    </label>
  );
}

/* ------------------------------------------------------------------ */
/* Feedback: avisos, vazio, carregamento                               */
/* ------------------------------------------------------------------ */

export function Alert({
  tone = "info", children,
}: { tone?: "info" | "ok" | "warn" | "danger"; children: ReactNode }) {
  const cfg = {
    info: { box: "bg-info-soft text-info", Icon: Info },
    ok: { box: "bg-ok-soft text-ok", Icon: CheckCircle2 },
    warn: { box: "bg-warn-soft text-warn", Icon: AlertTriangle },
    danger: { box: "bg-danger-soft text-danger", Icon: AlertTriangle },
  }[tone];
  return (
    <div role={tone === "danger" ? "alert" : "status"} className={`flex items-start gap-2.5 rounded-lg px-3.5 py-3 text-sm ${cfg.box}`}>
      <cfg.Icon size={16} className="mt-0.5 shrink-0" />
      <div className="min-w-0">{children}</div>
    </div>
  );
}

export function EmptyState({
  title, hint, action, icon,
}: { title: string; hint?: string; action?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-16 text-center">
      <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-line-soft text-faint">
        {icon ?? <Inbox size={20} />}
      </div>
      <p className="text-sm font-semibold text-ink">{title}</p>
      {hint && <p className="mt-1 max-w-sm text-sm text-muted">{hint}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`skeleton ${className}`} aria-hidden="true" />;
}

/** Esqueleto de uma tabela enquanto os dados carregam. */
export function TableSkeleton({ linhas = 6 }: { linhas?: number }) {
  return (
    <div className="space-y-3 p-5" aria-busy="true" aria-label="Carregando">
      {Array.from({ length: linhas }).map((_, i) => (
        <Skeleton key={i} className="h-9 w-full" />
      ))}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Modal                                                               */
/* ------------------------------------------------------------------ */

export function Modal({
  title, onClose, children, size = "md",
}: { title: string; onClose: () => void; children: ReactNode; size?: "md" | "lg" }) {
  const caixa = useRef<HTMLDivElement>(null);
  // Mantém a versão mais recente de onClose sem re-executar o efeito abaixo
  // (senão o foco voltaria para o modal a cada tecla digitada).
  const aoFechar = useRef(onClose);
  useEffect(() => { aoFechar.current = onClose; });

  useEffect(() => {
    // Fecha com Esc, trava a rolagem do fundo e move o foco para o modal.
    const aoTeclar = (e: KeyboardEvent) => e.key === "Escape" && aoFechar.current();
    document.addEventListener("keydown", aoTeclar);
    const overflowAnterior = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    caixa.current?.focus();
    return () => {
      document.removeEventListener("keydown", aoTeclar);
      document.body.style.overflow = overflowAnterior;
    };
  }, []);

  return (
    <div
      className="anim-fade fixed inset-0 z-50 flex items-end justify-center bg-ink/50 p-0 backdrop-blur-[2px] sm:items-center sm:p-4"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <div
        ref={caixa}
        tabIndex={-1}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={`anim-pop max-h-[92vh] w-full overflow-y-auto rounded-t-2xl bg-white p-6 shadow-[var(--shadow-pop)] outline-none sm:rounded-2xl ${
          size === "lg" ? "sm:max-w-xl" : "sm:max-w-md"
        }`}
      >
        <div className="mb-5 flex items-center justify-between gap-4">
          <h2 className="text-lg font-semibold text-ink">{title}</h2>
          <button
            onClick={onClose}
            aria-label="Fechar"
            className="rounded-md p-1.5 text-faint transition-colors hover:bg-line-soft hover:text-ink"
          >
            <X size={18} />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function ConfirmDialog({
  title, message, confirmLabel, loading, onConfirm, onCancel,
}: {
  title: string; message: ReactNode; confirmLabel: string; loading?: boolean;
  onConfirm: () => void; onCancel: () => void;
}) {
  return (
    <Modal title={title} onClose={onCancel}>
      <p className="text-sm leading-relaxed text-muted">{message}</p>
      <div className="mt-6 flex justify-end gap-2">
        <Button variant="secondary" onClick={onCancel}>Cancelar</Button>
        <Button variant="danger" onClick={onConfirm} loading={loading}>{confirmLabel}</Button>
      </div>
    </Modal>
  );
}
