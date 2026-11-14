import { createContext, useContext, useState, useCallback, type ReactNode } from "react";
import { api } from "../api/client";
import type { Usuario } from "../api/types";

interface AuthContextType {
  usuario: Usuario | null;
  carregando: boolean;
  login: (email: string, senha: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(() => {
    const raw = localStorage.getItem("usuario");
    return raw ? JSON.parse(raw) : null;
  });
  const [carregando, setCarregando] = useState(false);

  const login = useCallback(async (email: string, senha: string) => {
    setCarregando(true);
    try {
      const resp = await api.post("/auth/login", { email, senha });
      localStorage.setItem("token", resp.data.access_token);
      localStorage.setItem("usuario", JSON.stringify(resp.data.usuario));
      setUsuario(resp.data.usuario);
    } finally {
      setCarregando(false);
    }
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem("token");
    localStorage.removeItem("usuario");
    setUsuario(null);
  }, []);

  return (
    <AuthContext.Provider value={{ usuario, carregando, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth deve ser usado dentro de AuthProvider");
  return ctx;
}
