/** Marca do sistema: três colunas de nível crescente (remete ao medidor de estoque). */
export default function Logo({ size = 36 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <rect width="64" height="64" rx="14" fill="var(--color-brand)" />
      <rect x="14" y="34" width="9" height="16" rx="2.5" fill="#fff" opacity=".55" />
      <rect x="27.5" y="24" width="9" height="26" rx="2.5" fill="#fff" opacity=".8" />
      <rect x="41" y="14" width="9" height="36" rx="2.5" fill="#fff" />
    </svg>
  );
}
