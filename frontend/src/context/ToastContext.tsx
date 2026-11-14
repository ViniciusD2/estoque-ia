import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { CheckCircle2, AlertCircle, X } from "lucide-react";

type TipoToast = "ok" | "erro";
interface ItemToast { id: number; tipo: TipoToast; texto: string }

interface ToastContextType {
  sucesso: (texto: string) => void;
  erro: (texto: string) => void;
}

const ToastContext = createContext<ToastContextType | null>(null);

/** Avisos temporários no canto da tela ("Produto salvo", "Falha ao exportar"...). */
export function ToastProvider({ children }: { children: ReactNode }) {
  const [itens, setItens] = useState<ItemToast[]>([]);

  const remover = useCallback((id: number) => {
    setItens((atual) => atual.filter((t) => t.id !== id));
  }, []);

  const adicionar = useCallback((tipo: TipoToast, texto: string) => {
    const id = Date.now() + Math.random();
    setItens((atual) => [...atual, { id, tipo, texto }]);
    setTimeout(() => remover(id), tipo === "erro" ? 6000 : 3500);
  }, [remover]);

  const valor = useMemo<ToastContextType>(
    () => ({ sucesso: (t) => adicionar("ok", t), erro: (t) => adicionar("erro", t) }),
    [adicionar],
  );

  return (
    <ToastContext.Provider value={valor}>
      {children}
      <div className="pointer-events-none fixed inset-x-0 bottom-4 z-[60] flex flex-col items-center gap-2 px-4 sm:items-end sm:px-6">
        {itens.map((t) => (
          <div
            key={t.id}
            role={t.tipo === "erro" ? "alert" : "status"}
            className="anim-pop pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-xl bg-ink px-4 py-3 text-sm text-white shadow-[var(--shadow-pop)]"
          >
            {t.tipo === "ok" ? (
              <CheckCircle2 size={18} className="mt-0.5 shrink-0 text-[#5fd3a6]" />
            ) : (
              <AlertCircle size={18} className="mt-0.5 shrink-0 text-[#ff8f8d]" />
            )}
            <p className="flex-1">{t.texto}</p>
            <button onClick={() => remover(t.id)} aria-label="Dispensar aviso" className="text-white/50 hover:text-white">
              <X size={16} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast deve ser usado dentro de ToastProvider");
  return ctx;
}
