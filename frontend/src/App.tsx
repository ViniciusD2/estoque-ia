import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Produtos from "./pages/Produtos";
import Vendas from "./pages/Vendas";
import Estoque from "./pages/Estoque";
import Previsoes from "./pages/Previsoes";
import Alertas from "./pages/Alertas";
import Relatorios from "./pages/Relatorios";
import Pedidos from "./pages/Pedidos";

function RotaProtegida({ children }: { children: React.ReactNode }) {
  const { usuario } = useAuth();
  if (!usuario) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route
              path="/"
              element={
                <RotaProtegida>
                  <Layout />
                </RotaProtegida>
              }
            >
              <Route index element={<Dashboard />} />
              <Route path="produtos" element={<Produtos />} />
              <Route path="vendas" element={<Vendas />} />
              <Route path="estoque" element={<Estoque />} />
              <Route path="previsoes" element={<Previsoes />} />
              <Route path="alertas" element={<Alertas />} />
              <Route path="pedidos" element={<Pedidos />} />
              <Route path="relatorios" element={<Relatorios />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </AuthProvider>
  );
}
