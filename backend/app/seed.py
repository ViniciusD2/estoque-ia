"""
Popula o banco de dados com dados de DEMONSTRAÇÃO para fins acadêmicos.

IMPORTANTE (transparência científica): as vendas geradas aqui são
SIMULADAS. Usamos padrões plausíveis (tendência, sazonalidade semanal,
ruído aleatório e promoções ocasionais) para que o módulo de Machine
Learning tenha um histórico suficiente para treinar e ser avaliado,
mas os números NÃO representam vendas reais de nenhuma empresa. Isso
deve ser citado explicitamente em qualquer relatório/artigo derivado
deste projeto (ver docs/ARTIGO_CIENTIFICO.md, seção de limitações).

Execução:
    python -m app.seed
"""
import random
from datetime import datetime, timedelta

import numpy as np

from app.database import Base, engine, SessionLocal
from app import models, auth
from app.ml import pipeline

random.seed(42)
np.random.seed(42)

DIAS_HISTORICO = 150  # ~5 meses de histórico simulado


PRODUTOS_DEMO = [
    # (sku, nome, categoria, preco_compra, preco_venda, estoque_min, estoque_max, media_base, tendencia, sazonal_fds)
    ("ALM-001", "Arroz Branco 5kg", "Alimentos", 18.00, 26.90, 30, 300, 8.0, 0.01, 1.3),
    ("ALM-002", "Feijão Carioca 1kg", "Alimentos", 6.50, 9.90, 40, 400, 10.0, 0.00, 1.2),
    ("ALM-003", "Óleo de Soja 900ml", "Alimentos", 5.80, 8.50, 30, 300, 7.5, -0.01, 1.1),
    ("ALM-004", "Açúcar Refinado 1kg", "Alimentos", 3.20, 5.20, 40, 350, 6.0, 0.00, 1.1),
    ("BEB-001", "Refrigerante Cola 2L", "Bebidas", 6.00, 9.90, 25, 250, 9.0, 0.02, 1.6),
    ("BEB-002", "Água Mineral 500ml (fardo)", "Bebidas", 12.00, 18.00, 15, 150, 4.0, 0.01, 1.4),
    ("BEB-003", "Suco de Laranja 1L", "Bebidas", 5.50, 8.90, 20, 200, 3.5, 0.00, 1.2),
    ("LIM-001", "Detergente Neutro 500ml", "Limpeza", 1.80, 3.20, 25, 250, 4.0, 0.00, 0.9),
    ("LIM-002", "Sabão em Pó 1kg", "Limpeza", 9.50, 14.90, 15, 150, 2.5, 0.00, 0.9),
    ("LIM-003", "Desinfetante 1L", "Limpeza", 4.20, 6.90, 20, 200, 3.0, 0.00, 0.9),
    ("HIG-001", "Papel Higiênico (12 rolos)", "Higiene", 16.00, 24.90, 20, 200, 3.5, 0.015, 1.0),
    ("HIG-002", "Sabonete Líquido 250ml", "Higiene", 5.00, 8.50, 20, 200, 2.5, 0.00, 0.9),
    ("PAD-001", "Pão de Forma Integral", "Padaria", 4.50, 7.90, 15, 100, 5.0, -0.02, 1.3),
    ("PAD-002", "Bolo de Chocolate (unid.)", "Padaria", 8.00, 15.90, 5, 40, 1.5, 0.00, 1.5),
    ("HOR-001", "Tomate Salada (kg)", "Hortifruti", 3.50, 6.90, 20, 120, 6.0, 0.00, 1.2),
    ("HOR-002", "Banana Prata (kg)", "Hortifruti", 2.20, 4.50, 20, 120, 7.0, 0.00, 1.0),
]

FORNECEDORES_DEMO = [
    ("Distribuidora Central LTDA", "contato@distribuidoracentral.com.br", "12.345.678/0001-90"),
    ("Atacadão Bom Preço", "vendas@atacadaobompreco.com.br", "23.456.789/0001-01"),
    ("Fornecedor Regional Norte", "comercial@fornecedorregional.com.br", "34.567.890/0001-12"),
]


def gerar_venda_diaria(media_base: float, tendencia: float, sazonal_fds: float,
                        dia_indice: int, dia_semana: int, promocao: bool) -> int:
    """Gera a quantidade vendida simulada para um produto em um dia específico."""
    valor = media_base * (1 + tendencia * dia_indice / 30)  # tendência ao longo do tempo
    if dia_semana >= 5:  # sábado/domingo
        valor *= sazonal_fds
    if promocao:
        valor *= 1.4
    valor += np.random.normal(0, media_base * 0.25)  # ruído
    return max(0, int(round(valor)))


def popular_banco():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if db.query(models.Usuario).first():
            print("Banco já contém dados. Seed abortado para evitar duplicação.")
            print("Para recriar do zero, apague o arquivo estoque_ia.db e rode novamente.")
            return

        print("Criando usuários...")
        admin = models.Usuario(
            nome="Administrador", email="admin@estoqueia.com.br",
            senha_hash=auth.gerar_hash_senha("admin123"), papel=models.PapelUsuario.ADMIN,
        )
        funcionario = models.Usuario(
            nome="Funcionário Demo", email="funcionario@estoqueia.com.br",
            senha_hash=auth.gerar_hash_senha("func123"), papel=models.PapelUsuario.FUNCIONARIO,
        )
        db.add_all([admin, funcionario])
        db.commit()

        print("Criando categorias e fornecedores...")
        categorias_nomes = sorted(set(p[2] for p in PRODUTOS_DEMO))
        categorias = {nome: models.Categoria(nome=nome) for nome in categorias_nomes}
        db.add_all(categorias.values())

        fornecedores = [models.Fornecedor(nome=n, contato=c, cnpj=doc) for n, c, doc in FORNECEDORES_DEMO]
        db.add_all(fornecedores)
        db.commit()

        print(f"Criando {len(PRODUTOS_DEMO)} produtos...")
        produtos = []
        for i, (sku, nome, cat, p_compra, p_venda, e_min, e_max, media_base, tend, saz) in enumerate(PRODUTOS_DEMO):
            produto = models.Produto(
                sku=sku, nome=nome, categoria_id=categorias[cat].id,
                fornecedor_id=fornecedores[i % len(fornecedores)].id,
                preco_compra=p_compra, preco_venda=p_venda,
                estoque_atual=int(media_base * 20),  # estoque inicial confortável
                estoque_minimo=e_min, estoque_maximo=e_max,
            )
            db.add(produto)
            produtos.append((produto, media_base, tend, saz))
        db.commit()

        print(f"Gerando {DIAS_HISTORICO} dias de histórico de vendas simuladas...")
        data_inicio = datetime.utcnow() - timedelta(days=DIAS_HISTORICO)

        for dia_idx in range(DIAS_HISTORICO):
            data_dia = data_inicio + timedelta(days=dia_idx)
            dia_semana = data_dia.weekday()
            # "Promoções" simuladas: ~1 semana a cada 6, em produtos aleatórios
            em_promocao = (dia_idx // 7) % 6 == 0

            for produto, media_base, tend, saz in produtos:
                promo_produto = em_promocao and random.random() < 0.3
                qtd = gerar_venda_diaria(media_base, tend, saz, dia_idx, dia_semana, promo_produto)
                if qtd <= 0:
                    continue
                if qtd > produto.estoque_atual:
                    qtd = produto.estoque_atual
                if qtd <= 0:
                    continue

                preco_praticado = produto.preco_venda * (0.85 if promo_produto else 1.0)

                venda = models.Venda(
                    usuario_id=random.choice([admin.id, funcionario.id]),
                    data_hora=data_dia.replace(
                        hour=random.randint(8, 20), minute=random.randint(0, 59)
                    ),
                    valor_total=round(preco_praticado * qtd, 2),
                )
                db.add(venda)
                db.flush()

                db.add(models.ItemVenda(
                    venda_id=venda.id, produto_id=produto.id,
                    quantidade=qtd, preco_unitario=round(preco_praticado, 2),
                ))
                produto.estoque_atual -= qtd

                db.add(models.MovimentacaoEstoque(
                    produto_id=produto.id, tipo=models.TipoMovimentacao.SAIDA,
                    quantidade=qtd, motivo=f"Venda #{venda.id}",
                    data_hora=venda.data_hora,
                ))

                # Reposição automática simulada quando o estoque fica baixo,
                # para manter o cenário de demonstração realista
                if produto.estoque_atual <= produto.estoque_minimo:
                    qtd_entrada = int(media_base * 25)
                    produto.estoque_atual += qtd_entrada
                    db.add(models.MovimentacaoEstoque(
                        produto_id=produto.id, tipo=models.TipoMovimentacao.ENTRADA,
                        quantidade=qtd_entrada, motivo="Reposição automática (seed demo)",
                        data_hora=venda.data_hora,
                    ))

            if dia_idx % 30 == 0:
                db.commit()
                print(f"  ... {dia_idx}/{DIAS_HISTORICO} dias processados")

        db.commit()
        print("Histórico de vendas gerado.")

        # ------------------------------------------------------------------
        # Cenário de demonstração: eventos recentes de estoque.
        # Sem isso, a reposição automática simulada acima deixa TODOS os
        # produtos em situação adequada, e o painel/alertas ficariam sem
        # nada para mostrar. Estes eventos afetam apenas o estoque ATUAL
        # (registrados como movimentações); o histórico de VENDAS usado
        # para treinar os modelos de previsão não é alterado.
        # ------------------------------------------------------------------
        print("Registrando cenário de demonstração (perda e ajustes de inventário)...")
        agora = datetime.utcnow()
        por_sku = {p.sku: p for p, *_ in produtos}

        bolo = por_sku["PAD-002"]  # lote vencido: estoque zerado
        db.add(models.MovimentacaoEstoque(
            produto_id=bolo.id, tipo=models.TipoMovimentacao.PERDA,
            quantidade=bolo.estoque_atual, motivo="Lote vencido (cenário de demonstração)",
            data_hora=agora,
        ))
        bolo.estoque_atual = 0

        for sku, novo_estoque, motivo in [
            ("BEB-001", 18, "Inventário: contagem física abaixo do esperado"),
            ("HOR-001", 14, "Inventário: perdas no manuseio"),
        ]:
            produto = por_sku[sku]
            db.add(models.MovimentacaoEstoque(
                produto_id=produto.id, tipo=models.TipoMovimentacao.AJUSTE,
                quantidade=novo_estoque, motivo=f"{motivo} (cenário de demonstração)",
                data_hora=agora,
            ))
            produto.estoque_atual = novo_estoque
        db.commit()

        print("Executando pipeline de Machine Learning (previsões, recomendações e alertas)...")
        total = pipeline.executar_pipeline_completo(db, horizonte_dias=30)
        print(f"Pipeline executado para {total} produtos.")

        print("\n=== SEED CONCLUÍDO COM SUCESSO ===")
        print("Login admin:        admin@estoqueia.com.br / admin123")
        print("Login funcionário:  funcionario@estoqueia.com.br / func123")

    finally:
        db.close()


if __name__ == "__main__":
    popular_banco()
