export interface Usuario {
  id: number;
  nome: string;
  email: string;
  papel: "admin" | "funcionario";
  ativo: boolean;
}

export interface Categoria {
  id: number;
  nome: string;
  descricao?: string | null;
}

export interface Fornecedor {
  id: number;
  nome: string;
  contato?: string | null;
  cnpj?: string | null;
}

export interface Produto {
  id: number;
  sku: string;
  nome: string;
  categoria_id: number | null;
  fornecedor_id: number | null;
  preco_compra: number;
  preco_venda: number;
  estoque_atual: number;
  estoque_minimo: number;
  estoque_maximo: number;
  prazo_entrega_dias: number;
  ativo: boolean;
  criado_em: string;
}

export interface ItemVenda {
  id: number;
  produto_id: number;
  quantidade: number;
  preco_unitario: number;
}

export interface Venda {
  id: number;
  usuario_id: number | null;
  data_hora: string;
  valor_total: number;
  itens: ItemVenda[];
}

export interface Movimentacao {
  id: number;
  produto_id: number;
  tipo: "entrada" | "saida" | "ajuste" | "perda" | "devolucao";
  quantidade: number;
  motivo?: string | null;
  data_hora: string;
}

export interface Previsao {
  id: number;
  produto_id: number;
  metodo: "media_movel" | "regressao_linear" | "random_forest";
  horizonte_dias: number;
  valor_previsto: number;
  media_diaria_prevista: number;
  mae: number | null;
  rmse: number | null;
  mape: number | null;
  wape: number | null;
  mae_validacao: number | null;
  avaliacao_aninhada: boolean;
  melhor_modelo: boolean;
  gerado_em: string;
}

export interface Recomendacao {
  id: number;
  produto_id: number;
  estoque_atual: number;
  media_vendas_dia: number;
  demanda_prevista_periodo: number;
  estoque_seguranca: number;
  dias_ate_ruptura: number | null;
  risco: "baixo" | "medio" | "alto";
  quantidade_recomendada: number;
  prazo_entrega_dias: number;
  ponto_de_pedido: number;
  desvio_demanda: number | null;
  nivel_servico: number;
  gerado_em: string;
}

export interface Alerta {
  id: number;
  produto_id: number;
  tipo: string;
  severidade: "critico" | "baixo" | "tendencia_alta" | "baixa_movimentacao" | "adequado";
  mensagem: string;
  lido: boolean;
  criado_em: string;
}

export interface DashboardResumo {
  total_produtos: number;
  valor_total_estoque: number;
  produtos_estoque_baixo: number;
  produtos_criticos: number;
  vendas_hoje: number;
  vendas_semana: number;
  vendas_mes: number;
  produtos_mais_vendidos: { produto_id: number; nome: string; total_vendido: number }[];
  produtos_menos_vendidos: { produto_id: number; nome: string; total_vendido: number }[];
  alertas_recentes: Alerta[];
}

export interface Pedido {
  id: number;
  produto_id: number;
  recomendacao_id: number | null;
  quantidade: number;
  status: "pendente" | "recebido" | "cancelado";
  observacao: string | null;
  criado_em: string;
  recebido_em: string | null;
}
