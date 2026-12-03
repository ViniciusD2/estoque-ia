import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard, Package, ShoppingCart, ArrowLeftRight,
  TrendingUp, Bell, ClipboardList, FileBarChart, LogOut, Menu, X, type LucideIcon,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api } from "../api/client";
import Logo from "./Logo";

interface ItemMenu { to: string; label: string; icon: LucideIcon; end?: boolean; contador?: boolean }

const GRUPOS: { titulo: string; itens: ItemMenu[] }[] = [
  {
    titulo: "Operação",
    itens: [
      { to: "/", label: "Painel", icon: LayoutDashboard, end: true },
      { to: "/produtos", label: "Produtos", icon: Package },
      { to: "/vendas", label: "Vendas", icon: ShoppingCart },
      { to: "/estoque", label: "Estoque", icon: ArrowLeftRight },
    ],
  },
  {
    titulo: "Inteligência",
    itens: [
      { to: "/previsoes", label: "Previsão e reposição", icon: TrendingUp },
      { to: "/alertas", label: "Alertas", icon: Bell, contador: true },
      { to: "/pedidos", label: "Pedidos de reposição", icon: ClipboardList },
    ],
  },
  {
    titulo: "Dados",
    itens: [{ to: "/relatorios", label: "Relatórios", icon: FileBarChart }],
  },
];

/** Evento disparado quando alertas são lidos/gerados, para atualizar o contador do menu. */
export const EVENTO_ALERTAS = "alertas:atualizados";

export default function Layout() {
  const { usuario, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [menuAberto, setMenuAberto] = useState(false);
  const [naoLidos, setNaoLidos] = useState(0);

  // Contador de alertas não lidos exibido no menu.
  useEffect(() => {
    let ativo = true;
    async function buscar() {
      try {
        const r = await api.get("/alertas", { params: { apenas_nao_lidos: true } });
        if (ativo) setNaoLidos(Array.isArray(r.data) ? r.data.length : 0);
      } catch {
        /* o contador é opcional: falha silenciosa */
      }
    }
    buscar();
    window.addEventListener(EVENTO_ALERTAS, buscar);
    return () => {
      ativo = false;
      window.removeEventListener(EVENTO_ALERTAS, buscar);
    };
  }, [pathname]);

  function sair() {
    logout();
    navigate("/login");
  }

  const iniciais = (usuario?.nome ?? "?")
    .split(" ").filter(Boolean).slice(0, 2).map((p) => p[0]?.toUpperCase()).join("");

  const menu = (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-3 px-5 pb-6 pt-6">
        <Logo />
        <div>
          <p className="font-display text-[1.05rem] font-semibold leading-tight text-white">Estoque IA</p>
          <p className="text-xs text-white/50">Previsão de demanda</p>
        </div>
      </div>

      <nav className="flex-1 space-y-6 overflow-y-auto px-3 pb-4" aria-label="Navegação principal">
        {GRUPOS.map((grupo) => (
          <div key={grupo.titulo}>
            <p className="mb-1.5 px-3 text-xs font-medium text-white/40">{grupo.titulo}</p>
            <div className="space-y-0.5">
              {grupo.itens.map(({ to, label, icon: Icon, end, contador }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={end}
                  onClick={() => setMenuAberto(false)}
                  className={({ isActive }) =>
                    `group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors ${
                      isActive
                        ? "bg-white/10 font-medium text-white"
                        : "text-white/65 hover:bg-white/5 hover:text-white"
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      {isActive && (
                        <span className="absolute inset-y-2 left-0 w-[3px] rounded-r bg-[#7b97ff]" aria-hidden="true" />
                      )}
                      <Icon size={18} strokeWidth={1.9} />
                      <span className="flex-1">{label}</span>
                      {contador && naoLidos > 0 && (
                        <span className="rounded-full bg-danger px-2 py-0.5 text-[11px] font-semibold leading-none text-white tabular-nums">
                          {naoLidos > 99 ? "99+" : naoLidos}
                        </span>
                      )}
                    </>
                  )}
                </NavLink>
              ))}
            </div>
          </div>
        ))}
      </nav>

      <div className="border-t border-white/10 p-3">
        <div className="flex items-center gap-3 rounded-lg px-3 py-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-white/10 text-sm font-semibold text-white">
            {iniciais}
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-white">{usuario?.nome}</p>
            <p className="text-xs text-white/50">
              {usuario?.papel === "admin" ? "Administrador" : "Funcionário"}
            </p>
          </div>
        </div>
        <button
          onClick={sair}
          className="mt-1 flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-white/65 transition-colors hover:bg-white/5 hover:text-white"
        >
          <LogOut size={18} strokeWidth={1.9} />
          Sair
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-canvas lg:flex">
      {/* Menu fixo (telas grandes) */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 bg-ink lg:block">{menu}</aside>

      {/* Barra superior + menu deslizante (celular/tablet) */}
      <header className="sticky top-0 z-30 flex items-center justify-between bg-ink px-4 py-3 lg:hidden">
        <div className="flex items-center gap-2.5">
          <Logo size={30} />
          <span className="font-display text-base font-semibold text-white">Estoque IA</span>
        </div>
        <button
          onClick={() => setMenuAberto(true)}
          aria-label="Abrir menu"
          className="relative rounded-lg p-2 text-white/80 hover:bg-white/10"
        >
          <Menu size={22} />
          {naoLidos > 0 && <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-danger" />}
        </button>
      </header>

      {menuAberto && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="anim-fade absolute inset-0 bg-ink/60" onClick={() => setMenuAberto(false)} />
          <aside className="anim-pop absolute inset-y-0 left-0 w-72 max-w-[85vw] bg-ink">
            <button
              onClick={() => setMenuAberto(false)}
              aria-label="Fechar menu"
              className="absolute right-3 top-4 rounded-lg p-2 text-white/70 hover:bg-white/10"
            >
              <X size={20} />
            </button>
            {menu}
          </aside>
        </div>
      )}

      <main className="min-w-0 flex-1">
        <div className="mx-auto max-w-[1360px] px-4 py-6 sm:px-6 lg:px-10 lg:py-9">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
