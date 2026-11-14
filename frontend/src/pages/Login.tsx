import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Eye, EyeOff, LineChart, BellRing, PackageCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { mensagemDeErro } from "../api/client";
import { Alert, Button, Field, Input } from "../components/ui";
import StockGauge from "../components/StockGauge";
import Logo from "../components/Logo";

const CONTAS_DEMO = [
  { rotulo: "Administrador", email: "admin@estoqueia.com.br", senha: "admin123" },
  { rotulo: "Funcionário", email: "funcionario@estoqueia.com.br", senha: "func123" },
];

const DIFERENCIAIS = [
  { icon: LineChart, titulo: "Previsão de demanda", texto: "Três modelos de Machine Learning disputam a melhor previsão para cada produto." },
  { icon: BellRing, titulo: "Alertas de ruptura", texto: "Saiba em quantos dias o estoque acaba antes que o produto falte na prateleira." },
  { icon: PackageCheck, titulo: "Reposição sugerida", texto: "A quantidade ideal de compra é calculada automaticamente, com estoque de segurança." },
];

export default function Login() {
  const { usuario, login, carregando } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState(CONTAS_DEMO[0].email);
  const [senha, setSenha] = useState(CONTAS_DEMO[0].senha);
  const [verSenha, setVerSenha] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  // Quem já está autenticado não precisa ver o login de novo.
  if (usuario) return <Navigate to="/" replace />;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErro(null);
    try {
      await login(email, senha);
      navigate("/");
    } catch (err) {
      const semConexao = !(err as { response?: unknown }).response;
      setErro(
        semConexao
          ? mensagemDeErro(err, "")
          : "E-mail ou senha inválidos. Verifique os dados e tente novamente.",
      );
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
      {/* Apresentação */}
      <section className="relative hidden flex-col justify-between overflow-hidden bg-ink p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <Logo size={40} />
          <div>
            <p className="font-display text-xl font-semibold leading-tight">Estoque IA</p>
            <p className="text-sm text-white/55">Gestão inteligente de estoque</p>
          </div>
        </div>

        <div className="max-w-xl">
          <h2 className="text-[2.6rem] font-semibold leading-[1.1] tracking-tight">
            Saiba o que repor antes que o estoque acabe.
          </h2>
          <p className="mt-5 max-w-md text-base leading-relaxed text-white/65">
            Cadastro de produtos, vendas e movimentações em um só lugar, com previsão de demanda
            feita a partir do seu próprio histórico de vendas.
          </p>

          <ul className="mt-10 space-y-5">
            {DIFERENCIAIS.map(({ icon: Icon, titulo, texto }) => (
              <li key={titulo} className="flex gap-4">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-white/10 text-[#9db3ff]">
                  <Icon size={20} />
                </div>
                <div>
                  <p className="font-semibold">{titulo}</p>
                  <p className="mt-0.5 text-sm leading-relaxed text-white/60">{texto}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>

        {/* Ilustração: o medidor de estoque, assinatura visual do sistema */}
        <div aria-hidden="true" className="max-w-md rounded-xl bg-white p-5 text-ink shadow-[var(--shadow-pop)]">
          <p className="mb-4 text-sm font-semibold">Níveis de estoque</p>
          <div className="space-y-4">
            {[
              { nome: "Arroz Branco 5kg", atual: 212, minimo: 30, maximo: 300 },
              { nome: "Refrigerante Cola 2L", atual: 22, minimo: 25, maximo: 250 },
              { nome: "Bolo de Chocolate", atual: 0, minimo: 5, maximo: 40 },
            ].map((p) => (
              <div key={p.nome}>
                <p className="mb-1 text-xs text-muted">{p.nome}</p>
                <StockGauge atual={p.atual} minimo={p.minimo} maximo={p.maximo} />
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Formulário */}
      <section className="flex items-center justify-center bg-canvas px-5 py-10 sm:px-10">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <Logo size={38} />
            <p className="font-display text-xl font-semibold">Estoque IA</p>
          </div>

          <h1 className="text-[1.75rem] font-semibold text-ink">Entrar</h1>
          <p className="mt-1.5 text-sm text-muted">Acesse o painel de gestão de estoque.</p>

          <form onSubmit={handleSubmit} className="mt-8 space-y-4">
            <Field label="E-mail">
              <Input
                type="email" value={email} autoComplete="username" required
                onChange={(e) => setEmail(e.target.value)}
              />
            </Field>
            <Field label="Senha">
              <div className="relative">
                <Input
                  type={verSenha ? "text" : "password"} value={senha} autoComplete="current-password" required
                  className="pr-11" onChange={(e) => setSenha(e.target.value)}
                />
                <button
                  type="button"
                  onClick={() => setVerSenha((v) => !v)}
                  aria-label={verSenha ? "Ocultar senha" : "Mostrar senha"}
                  className="absolute right-1.5 top-1/2 -translate-y-1/2 rounded-md p-2 text-faint hover:text-ink"
                >
                  {verSenha ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </Field>

            {erro && <Alert tone="danger">{erro}</Alert>}

            <Button type="submit" loading={carregando} className="w-full">
              {carregando ? "Entrando..." : "Entrar"}
            </Button>
          </form>

          <div className="mt-8 border-t border-line pt-6">
            <p className="mb-3 text-sm font-medium text-ink">Contas de demonstração</p>
            <div className="grid grid-cols-2 gap-2">
              {CONTAS_DEMO.map((c) => (
                <button
                  key={c.email}
                  type="button"
                  onClick={() => { setEmail(c.email); setSenha(c.senha); setErro(null); }}
                  className="rounded-lg border border-line bg-white px-3 py-2.5 text-left transition-colors hover:border-brand/40 hover:bg-brand-soft/50"
                >
                  <span className="block text-sm font-medium text-ink">{c.rotulo}</span>
                  <span className="mt-0.5 block break-all text-xs text-muted">{c.email}</span>
                </button>
              ))}
            </div>
            <p className="mt-3 text-xs text-faint">
              Clique em uma conta para preencher o formulário automaticamente.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
