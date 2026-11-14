import { useState } from "react";
import { FileDown, FileText, ShoppingCart, Boxes, Trophy, ClipboardList } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { API_URL } from "../api/client";
import { PageHeader, Panel, Button } from "../components/ui";
import { useToast } from "../context/ToastContext";

const RELATORIOS: { chave: string; titulo: string; descricao: string; icon: LucideIcon }[] = [
  { chave: "vendas", titulo: "Relatório de vendas", descricao: "Histórico de vendas dos últimos 30 dias.", icon: ShoppingCart },
  { chave: "estoque", titulo: "Relatório de estoque", descricao: "Posição atual de estoque e valor por produto.", icon: Boxes },
  { chave: "produtos-mais-vendidos", titulo: "Produtos mais vendidos", descricao: "Ranking dos produtos por quantidade vendida.", icon: Trophy },
  { chave: "recomendacoes-reposicao", titulo: "Recomendações de reposição", descricao: "Última recomendação de compra gerada pela IA para cada produto.", icon: ClipboardList },
];

export default function Relatorios() {
  const toast = useToast();
  const [baixando, setBaixando] = useState<string | null>(null);

  async function baixar(chave: string, formato: "csv" | "pdf") {
    const id = `${chave}-${formato}`;
    setBaixando(id);
    try {
      const token = localStorage.getItem("token");
      const resp = await fetch(`${API_URL}/relatorios/${chave}?formato=${formato}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!resp.ok) {
        throw new Error(resp.status === 403 ? "Você não tem permissão para exportar este relatório." : "Falha ao gerar o relatório.");
      }
      const blob = await resp.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${chave}.${formato}`;
      a.click();
      window.URL.revokeObjectURL(url);
      toast.sucesso(`Relatório exportado em ${formato.toUpperCase()}.`);
    } catch (e) {
      toast.erro(e instanceof TypeError ? "Não foi possível conectar à API." : (e as Error).message);
    } finally {
      setBaixando(null);
    }
  }

  return (
    <div>
      <PageHeader title="Relatórios" subtitle="Exporte os dados do sistema em CSV (planilhas) ou PDF (impressão)." />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {RELATORIOS.map((r) => (
          <Panel key={r.chave} className="flex flex-col p-5 sm:p-6">
            <div className="flex items-start gap-4">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-brand-soft text-brand">
                <r.icon size={21} />
              </div>
              <div>
                <h2 className="text-base font-semibold text-ink">{r.titulo}</h2>
                <p className="mt-1 text-sm text-muted">{r.descricao}</p>
              </div>
            </div>
            <div className="mt-5 flex gap-2 pl-[3.75rem]">
              <Button variant="secondary" size="sm" loading={baixando === `${r.chave}-csv`} icon={<FileDown size={15} />} onClick={() => baixar(r.chave, "csv")}>
                CSV
              </Button>
              <Button variant="secondary" size="sm" loading={baixando === `${r.chave}-pdf`} icon={<FileText size={15} />} onClick={() => baixar(r.chave, "pdf")}>
                PDF
              </Button>
            </div>
          </Panel>
        ))}
      </div>
    </div>
  );
}
