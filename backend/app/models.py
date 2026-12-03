"""
Modelos ORM (SQLAlchemy) que representam as entidades do banco de dados.

Entidades: usuarios, categorias, fornecedores, produtos, vendas,
itens_venda, movimentacoes_estoque, previsoes, recomendacoes, alertas.
"""
import enum
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Float, ForeignKey, DateTime, Enum, Boolean, Text
)
from sqlalchemy.orm import relationship

from app.database import Base


class PapelUsuario(str, enum.Enum):
    ADMIN = "admin"
    FUNCIONARIO = "funcionario"


class TipoMovimentacao(str, enum.Enum):
    ENTRADA = "entrada"
    SAIDA = "saida"
    AJUSTE = "ajuste"
    PERDA = "perda"
    DEVOLUCAO = "devolucao"


class MetodoPrevisao(str, enum.Enum):
    MEDIA_MOVEL = "media_movel"
    REGRESSAO_LINEAR = "regressao_linear"
    RANDOM_FOREST = "random_forest"


class NivelRisco(str, enum.Enum):
    BAIXO = "baixo"
    MEDIO = "medio"
    ALTO = "alto"


class SeveridadeAlerta(str, enum.Enum):
    CRITICO = "critico"        # vermelho
    BAIXO_ESTOQUE = "baixo"    # laranja
    TENDENCIA_ALTA = "tendencia_alta"   # amarelo
    BAIXA_MOVIMENTACAO = "baixa_movimentacao"  # azul
    ADEQUADO = "adequado"      # verde


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    senha_hash = Column(String(255), nullable=False)
    papel = Column(Enum(PapelUsuario), default=PapelUsuario.FUNCIONARIO, nullable=False)
    ativo = Column(Boolean, default=True)
    criado_em = Column(DateTime, default=datetime.utcnow)

    vendas = relationship("Venda", back_populates="usuario")


class Categoria(Base):
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), unique=True, nullable=False)
    descricao = Column(String(255), nullable=True)

    produtos = relationship("Produto", back_populates="categoria")


class Fornecedor(Base):
    __tablename__ = "fornecedores"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(150), nullable=False)
    contato = Column(String(150), nullable=True)
    cnpj = Column(String(20), nullable=True)

    produtos = relationship("Produto", back_populates="fornecedor")


class Produto(Base):
    __tablename__ = "produtos"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False, index=True)
    nome = Column(String(150), nullable=False)
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=True)
    fornecedor_id = Column(Integer, ForeignKey("fornecedores.id"), nullable=True)
    preco_compra = Column(Float, nullable=False, default=0.0)
    preco_venda = Column(Float, nullable=False, default=0.0)
    estoque_atual = Column(Integer, nullable=False, default=0)
    estoque_minimo = Column(Integer, nullable=False, default=0)
    estoque_maximo = Column(Integer, nullable=False, default=0)
    # Prazo de fornecimento (lead time): dias entre fazer o pedido e receber a mercadoria
    prazo_entrega_dias = Column(Integer, nullable=False, default=3)
    ativo = Column(Boolean, default=True)
    criado_em = Column(DateTime, default=datetime.utcnow)

    categoria = relationship("Categoria", back_populates="produtos")
    fornecedor = relationship("Fornecedor", back_populates="produtos")
    itens_venda = relationship("ItemVenda", back_populates="produto")
    movimentacoes = relationship("MovimentacaoEstoque", back_populates="produto")
    previsoes = relationship("Previsao", back_populates="produto")
    recomendacoes = relationship("Recomendacao", back_populates="produto")
    alertas = relationship("Alerta", back_populates="produto")
    pedidos = relationship("PedidoReposicao", back_populates="produto")


class Venda(Base):
    __tablename__ = "vendas"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    data_hora = Column(DateTime, default=datetime.utcnow, index=True)
    valor_total = Column(Float, nullable=False, default=0.0)

    usuario = relationship("Usuario", back_populates="vendas")
    itens = relationship("ItemVenda", back_populates="venda", cascade="all, delete-orphan")


class ItemVenda(Base):
    __tablename__ = "itens_venda"

    id = Column(Integer, primary_key=True, index=True)
    venda_id = Column(Integer, ForeignKey("vendas.id"), nullable=False)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    quantidade = Column(Integer, nullable=False)
    preco_unitario = Column(Float, nullable=False)

    venda = relationship("Venda", back_populates="itens")
    produto = relationship("Produto", back_populates="itens_venda")


class MovimentacaoEstoque(Base):
    __tablename__ = "movimentacoes_estoque"

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    tipo = Column(Enum(TipoMovimentacao), nullable=False)
    quantidade = Column(Integer, nullable=False)
    motivo = Column(String(255), nullable=True)
    data_hora = Column(DateTime, default=datetime.utcnow, index=True)

    produto = relationship("Produto", back_populates="movimentacoes")


class Previsao(Base):
    __tablename__ = "previsoes"

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    metodo = Column(Enum(MetodoPrevisao), nullable=False)
    horizonte_dias = Column(Integer, nullable=False, default=30)
    valor_previsto = Column(Float, nullable=False)
    media_diaria_prevista = Column(Float, nullable=False)
    mae = Column(Float, nullable=True)
    rmse = Column(Float, nullable=True)
    mape = Column(Float, nullable=True)
    wape = Column(Float, nullable=True)            # erro percentual ponderado (robusto a zeros)
    mae_validacao = Column(Float, nullable=True)   # critério da seleção (origens de validação)
    avaliacao_aninhada = Column(Boolean, default=False)  # validação e teste separados?
    melhor_modelo = Column(Boolean, default=False)
    gerado_em = Column(DateTime, default=datetime.utcnow)

    produto = relationship("Produto", back_populates="previsoes")


class Recomendacao(Base):
    __tablename__ = "recomendacoes"

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    previsao_id = Column(Integer, ForeignKey("previsoes.id"), nullable=True)
    estoque_atual = Column(Integer, nullable=False)
    media_vendas_dia = Column(Float, nullable=False)
    demanda_prevista_periodo = Column(Float, nullable=False)
    estoque_seguranca = Column(Integer, nullable=False)
    dias_ate_ruptura = Column(Float, nullable=True)
    risco = Column(Enum(NivelRisco), nullable=False)
    quantidade_recomendada = Column(Integer, nullable=False)
    prazo_entrega_dias = Column(Integer, nullable=False, default=3)
    ponto_de_pedido = Column(Integer, nullable=False, default=0)   # demanda no prazo + segurança
    desvio_demanda = Column(Float, nullable=True)                  # desvio-padrão diário recente
    nivel_servico = Column(Float, nullable=False, default=0.95)
    gerado_em = Column(DateTime, default=datetime.utcnow)

    produto = relationship("Produto", back_populates="recomendacoes")


class Alerta(Base):
    __tablename__ = "alertas"

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    tipo = Column(String(50), nullable=False)
    severidade = Column(Enum(SeveridadeAlerta), nullable=False)
    mensagem = Column(Text, nullable=False)
    lido = Column(Boolean, default=False)
    criado_em = Column(DateTime, default=datetime.utcnow, index=True)

    produto = relationship("Produto", back_populates="alertas")


class StatusPedido(str, enum.Enum):
    PENDENTE = "pendente"
    RECEBIDO = "recebido"
    CANCELADO = "cancelado"


class PedidoReposicao(Base):
    """Pedido de compra ao fornecedor. Ao ser recebido, gera uma entrada de estoque."""
    __tablename__ = "pedidos_reposicao"

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    recomendacao_id = Column(Integer, ForeignKey("recomendacoes.id"), nullable=True)
    quantidade = Column(Integer, nullable=False)
    status = Column(Enum(StatusPedido), nullable=False, default=StatusPedido.PENDENTE)
    observacao = Column(String(255), nullable=True)
    criado_em = Column(DateTime, default=datetime.utcnow, index=True)
    recebido_em = Column(DateTime, nullable=True)

    produto = relationship("Produto", back_populates="pedidos")
