"""
Schemas Pydantic: definem o formato dos dados que entram e saem da API,
garantindo validação automática e documentação (Swagger/OpenAPI).
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict

from app.models import (
    PapelUsuario, TipoMovimentacao, MetodoPrevisao, NivelRisco, SeveridadeAlerta,
    StatusPedido,
)


# ---------- Usuário / Auth ----------
class UsuarioCreate(BaseModel):
    nome: str
    email: EmailStr
    senha: str = Field(min_length=6)
    papel: PapelUsuario = PapelUsuario.FUNCIONARIO


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nome: str
    email: str
    papel: PapelUsuario
    ativo: bool


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioOut


# ---------- Categoria ----------
class CategoriaCreate(BaseModel):
    nome: str
    descricao: Optional[str] = None


class CategoriaOut(CategoriaCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------- Fornecedor ----------
class FornecedorCreate(BaseModel):
    nome: str
    contato: Optional[str] = None
    cnpj: Optional[str] = None


class FornecedorOut(FornecedorCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------- Produto ----------
class ProdutoCreate(BaseModel):
    sku: str
    nome: str
    categoria_id: Optional[int] = None
    fornecedor_id: Optional[int] = None
    preco_compra: float = Field(ge=0)
    preco_venda: float = Field(ge=0)
    estoque_atual: int = Field(ge=0, default=0)
    estoque_minimo: int = Field(ge=0, default=0)
    estoque_maximo: int = Field(ge=0, default=0)
    prazo_entrega_dias: int = Field(ge=0, le=180, default=3)


class ProdutoUpdate(BaseModel):
    nome: Optional[str] = None
    categoria_id: Optional[int] = None
    fornecedor_id: Optional[int] = None
    preco_compra: Optional[float] = None
    preco_venda: Optional[float] = None
    estoque_minimo: Optional[int] = None
    estoque_maximo: Optional[int] = None
    prazo_entrega_dias: Optional[int] = Field(default=None, ge=0, le=180)
    ativo: Optional[bool] = None


class ProdutoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sku: str
    nome: str
    categoria_id: Optional[int]
    fornecedor_id: Optional[int]
    preco_compra: float
    preco_venda: float
    estoque_atual: int
    estoque_minimo: int
    estoque_maximo: int
    prazo_entrega_dias: int = 3
    ativo: bool
    criado_em: datetime


# ---------- Venda ----------
class ItemVendaCreate(BaseModel):
    produto_id: int
    quantidade: int = Field(gt=0)


class VendaCreate(BaseModel):
    itens: List[ItemVendaCreate]
    # Opcional: data da venda (permite lançar vendas de dias anteriores, nunca futuras)
    data_hora: Optional[datetime] = None


class ItemVendaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    produto_id: int
    quantidade: int
    preco_unitario: float


class VendaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    usuario_id: Optional[int]
    data_hora: datetime
    valor_total: float
    itens: List[ItemVendaOut] = []


# ---------- Movimentação de estoque ----------
class MovimentacaoCreate(BaseModel):
    produto_id: int
    tipo: TipoMovimentacao
    quantidade: int = Field(gt=0)
    motivo: Optional[str] = None


class MovimentacaoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    produto_id: int
    tipo: TipoMovimentacao
    quantidade: int
    motivo: Optional[str]
    data_hora: datetime


# ---------- Previsão ----------
class PrevisaoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    produto_id: int
    metodo: MetodoPrevisao
    horizonte_dias: int
    valor_previsto: float
    media_diaria_prevista: float
    mae: Optional[float]
    rmse: Optional[float]
    mape: Optional[float]
    wape: Optional[float] = None
    mae_validacao: Optional[float] = None
    avaliacao_aninhada: bool = False
    melhor_modelo: bool
    gerado_em: datetime


# ---------- Recomendação ----------
class RecomendacaoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    produto_id: int
    estoque_atual: int
    media_vendas_dia: float
    demanda_prevista_periodo: float
    estoque_seguranca: int
    dias_ate_ruptura: Optional[float]
    risco: NivelRisco
    quantidade_recomendada: int
    prazo_entrega_dias: int = 3
    ponto_de_pedido: int = 0
    desvio_demanda: Optional[float] = None
    nivel_servico: float = 0.95
    gerado_em: datetime


# ---------- Alerta ----------
class AlertaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    produto_id: int
    tipo: str
    severidade: SeveridadeAlerta
    mensagem: str
    lido: bool
    criado_em: datetime


# ---------- Dashboard ----------
class DashboardResumo(BaseModel):
    total_produtos: int
    valor_total_estoque: float
    produtos_estoque_baixo: int
    produtos_criticos: int
    vendas_hoje: float
    vendas_semana: float
    vendas_mes: float
    produtos_mais_vendidos: List[dict]
    produtos_menos_vendidos: List[dict]
    alertas_recentes: List[AlertaOut]


# ---------- Pedido de reposição ----------
class PedidoCreate(BaseModel):
    produto_id: int
    quantidade: int = Field(gt=0)
    recomendacao_id: Optional[int] = None
    observacao: Optional[str] = Field(default=None, max_length=255)


class PedidoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    produto_id: int
    recomendacao_id: Optional[int]
    quantidade: int
    status: StatusPedido
    observacao: Optional[str]
    criado_em: datetime
    recebido_em: Optional[datetime]
