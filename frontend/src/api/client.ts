import axios from "axios";

// URL base da API. Em produção, configure via variável de ambiente Vite:
// VITE_API_URL=https://sua-api.com
export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Token expirado/inválido: volta para o login (exceto na própria tela de login).
    if (error.response?.status === 401 && !error.config?.url?.includes("/auth/login")) {
      localStorage.removeItem("token");
      localStorage.removeItem("usuario");
      if (!window.location.pathname.includes("/login")) {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

/**
 * Extrai uma mensagem legível de um erro de requisição.
 * Trata o `detail` do FastAPI (texto ou lista de erros de validação).
 */
export function mensagemDeErro(err: unknown, padrao: string): string {
  if (axios.isAxiosError(err)) {
    if (!err.response) {
      return "Não foi possível conectar à API. Verifique se o backend está em execução.";
    }
    const detalhe = err.response.data?.detail;
    if (typeof detalhe === "string") return detalhe;
    if (Array.isArray(detalhe) && detalhe.length > 0) {
      return detalhe.map((d: { msg?: string }) => d.msg).filter(Boolean).join("; ") || padrao;
    }
    if (err.response.status === 403) return "Você não tem permissão para esta ação.";
  }
  return padrao;
}
