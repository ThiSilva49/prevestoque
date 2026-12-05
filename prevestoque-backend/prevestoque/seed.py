"""Popula o banco com dados de demonstração: um mercadinho com 2 anos de vendas.

As vendas são simuladas com padrões reais de varejo: mais movimento no fim de
semana, sazonalidade anual (bebidas vendem mais no verão), tendência,
promoções esporádicas e ruído de Poisson. O estoque é reabastecido quando
cai abaixo do ponto de pedido, respeitando o prazo do fornecedor.
"""

import math
from datetime import date, timedelta

import numpy as np
from werkzeug.security import generate_password_hash

USUARIOS = [
    ("Administrador", "admin@prevestoque.com", "admin123", "admin"),
    ("Gerente da Loja", "gerente@prevestoque.com", "gerente123", "gerente"),
    ("Operador de Caixa", "operador@prevestoque.com", "operador123", "operador"),
]

FORNECEDORES = [
    ("Distribuidora Nordeste Bebidas", "12.345.678/0001-01", "(81) 3333-1001", "vendas@nebebidas.com.br", 5),
    ("Laticínios Vale Verde", "23.456.789/0001-02", "(81) 3333-1002", "pedidos@valeverde.com.br", 3),
    ("Panificadora Pão Nosso", "34.567.890/0001-03", "(81) 3333-1003", "contato@paonosso.com.br", 2),
    ("Atacadão Limpeza Total", "45.678.901/0001-04", "(81) 3333-1004", "comercial@limpezatotal.com.br", 10),
    ("Mercearia Atacadista Recife", "56.789.012/0001-05", "(81) 3333-1005", "vendas@marecife.com.br", 7),
]

# (categoria, sazonalidade anual: amplitude e pico em dias do ano, peso do fim de semana)
CATEGORIAS = {
    "Bebidas": (0.35, 15, 0.45),
    "Laticínios": (0.08, 200, 0.15),
    "Padaria": (0.05, 180, 0.30),
    "Limpeza": (0.05, 340, 0.10),
    "Higiene": (0.05, 340, 0.05),
    "Mercearia": (0.12, 350, 0.20),
}

# (sku, nome, categoria, fornecedor (índice), custo, venda, média de vendas/dia)
PRODUTOS = [
    ("BEB-001", "Refrigerante Cola 2L", "Bebidas", 0, 5.20, 8.99, 22),
    ("BEB-002", "Refrigerante Guaraná 2L", "Bebidas", 0, 4.80, 7.99, 18),
    ("BEB-003", "Água Mineral 500ml", "Bebidas", 0, 0.70, 2.00, 45),
    ("BEB-004", "Cerveja Lata 350ml", "Bebidas", 0, 2.60, 4.49, 60),
    ("BEB-005", "Suco de Laranja 1L", "Bebidas", 0, 4.10, 7.49, 9),
    ("BEB-006", "Água de Coco 1L", "Bebidas", 0, 5.90, 9.99, 7),
    ("LAT-001", "Leite Integral 1L", "Laticínios", 1, 3.90, 5.79, 40),
    ("LAT-002", "Iogurte Natural 170g", "Laticínios", 1, 1.60, 2.99, 14),
    ("LAT-003", "Queijo Mussarela kg", "Laticínios", 1, 32.00, 49.90, 6),
    ("LAT-004", "Manteiga 200g", "Laticínios", 1, 7.50, 11.99, 8),
    ("LAT-005", "Requeijão 200g", "Laticínios", 1, 5.40, 8.49, 9),
    ("PAD-001", "Pão Francês kg", "Padaria", 2, 9.00, 15.99, 30),
    ("PAD-002", "Pão de Forma 500g", "Padaria", 2, 5.20, 8.99, 12),
    ("PAD-003", "Bolo de Rolo 300g", "Padaria", 2, 8.00, 14.90, 5),
    ("PAD-004", "Biscoito Cream Cracker", "Padaria", 2, 3.10, 5.49, 15),
    ("LIM-001", "Detergente 500ml", "Limpeza", 3, 1.70, 2.99, 16),
    ("LIM-002", "Sabão em Pó 1kg", "Limpeza", 3, 9.80, 15.90, 8),
    ("LIM-003", "Água Sanitária 1L", "Limpeza", 3, 2.20, 3.99, 11),
    ("LIM-004", "Desinfetante 2L", "Limpeza", 3, 6.30, 10.49, 6),
    ("LIM-005", "Esponja Multiuso (3un)", "Limpeza", 3, 2.40, 4.49, 7),
    ("HIG-001", "Papel Higiênico 12 rolos", "Higiene", 3, 13.50, 21.90, 10),
    ("HIG-002", "Creme Dental 90g", "Higiene", 3, 2.90, 4.99, 12),
    ("HIG-003", "Sabonete 90g", "Higiene", 3, 1.20, 2.29, 20),
    ("HIG-004", "Shampoo 350ml", "Higiene", 3, 9.90, 16.90, 5),
    ("HIG-005", "Desodorante Aerosol", "Higiene", 3, 8.70, 14.49, 6),
    ("MER-001", "Arroz Branco 5kg", "Mercearia", 4, 19.90, 28.90, 14),
    ("MER-002", "Feijão Carioca 1kg", "Mercearia", 4, 6.40, 9.49, 18),
    ("MER-003", "Açúcar Cristal 1kg", "Mercearia", 4, 3.60, 5.49, 16),
    ("MER-004", "Café Torrado 250g", "Mercearia", 4, 11.20, 16.99, 13),
    ("MER-005", "Óleo de Soja 900ml", "Mercearia", 4, 5.90, 8.79, 12),
    ("MER-006", "Macarrão Espaguete 500g", "Mercearia", 4, 3.20, 4.99, 17),
    ("MER-007", "Flocão de Milho 500g", "Mercearia", 4, 1.80, 3.29, 21),
    ("MER-008", "Farinha de Mandioca 1kg", "Mercearia", 4, 5.10, 7.99, 9),
    ("MER-009", "Sardinha em Lata 125g", "Mercearia", 4, 3.90, 6.49, 8),
    ("MER-010", "Molho de Tomate 340g", "Mercearia", 4, 2.10, 3.79, 14),
    ("MER-011", "Charque kg", "Mercearia", 4, 34.00, 49.90, 4),
]

# Produtos cujo fornecedor "atrasou" nas últimas semanas: terminam abaixo do mínimo,
# para o painel ter alertas reais.
ATRASADOS = {"BEB-004", "LAT-001", "MER-004", "HIG-001", "PAD-002"}


def simular_vendas(rng, media, cat, dias, ord0, sku):
    amp, pico, fds = CATEGORIAS[cat]
    t = np.arange(dias)
    ordinais = ord0 + t
    dia_semana = (ordinais - 1) % 7
    dia_ano = np.array([date.fromordinal(int(o)).timetuple().tm_yday for o in ordinais])
    semana = np.where(dia_semana >= 4, 1 + fds, 1 - fds * 0.4)  # sex, sáb e dom vendem mais
    semana = np.where(dia_semana == 6, 1 + fds * 0.6, semana)   # domingo um pouco menos que sábado
    anual = 1 + amp * np.cos(2 * np.pi * (dia_ano - pico) / 365.25)
    tendencia = 1 + rng.uniform(-0.10, 0.25) * t / dias
    promo = np.ones(dias)
    for inicio in rng.choice(dias - 7, size=dias // 60, replace=False):
        promo[inicio:inicio + rng.integers(2, 6)] *= rng.uniform(1.4, 2.0)
    # datas comemorativas locais (São João e fim de ano)
    for i, o in enumerate(ordinais):
        d = date.fromordinal(int(o))
        if (d.month == 6 and 20 <= d.day <= 24) or (d.month == 12 and 20 <= d.day <= 31):
            promo[i] *= 1.3 if sku.startswith(("BEB", "MER", "PAD")) else 1.05
    lam = media * semana * anual * tendencia * promo
    return rng.poisson(lam)


def popular(db, dias=730, semente=42, fim=None, limite_produtos=None):
    rng = np.random.default_rng(semente)
    fim = fim or date.today() - timedelta(days=1)
    inicio = fim - timedelta(days=dias - 1)
    ord0 = inicio.toordinal()

    for nome, email, senha, perfil in USUARIOS:
        db.execute("INSERT INTO usuarios (nome, email, senha_hash, perfil) VALUES (?,?,?,?)",
                   (nome, email, generate_password_hash(senha), perfil))
    id_gerente, id_operador = 2, 3
    for f in FORNECEDORES:
        db.execute("INSERT INTO fornecedores (nome, cnpj, telefone, email, prazo_entrega_dias)"
                   " VALUES (?,?,?,?,?)", f)
    cat_ids = {}
    for c in CATEGORIAS:
        cat_ids[c] = db.execute("INSERT INTO categorias (nome) VALUES (?)", (c,)).lastrowid

    produtos = PRODUTOS[:limite_produtos] if limite_produtos else PRODUTOS
    movs = []
    for sku, nome, cat, forn, custo, venda, media in produtos:
        prazo = FORNECEDORES[forn][4]
        minimo = math.ceil(media * 3)  # estoque mínimo de cerca de 3 dias de venda
        demanda = simular_vendas(rng, media, cat, dias, ord0, sku)
        estoque = int(media * 20)
        movs.append((sku, "entrada", estoque, inicio.isoformat(), id_gerente, "Estoque inicial"))
        chegada, qtd_pedido = None, 0
        for i in range(dias):
            d = (inicio + timedelta(days=i)).isoformat()
            if chegada == i:
                estoque += qtd_pedido
                movs.append((sku, "entrada", qtd_pedido, d, id_gerente, "Reposição do fornecedor"))
                chegada = None
            vendido = int(min(demanda[i], estoque))
            if vendido > 0:
                estoque -= vendido
                movs.append((sku, "saida", vendido, d, id_operador, None))
            atrasado = sku in ATRASADOS and i > dias - 16
            if chegada is None and estoque <= media * (prazo + 6) and not atrasado:
                qtd_pedido = int(media * rng.uniform(18, 26))
                chegada = i + prazo
        pid = db.execute(
            "INSERT INTO produtos (sku, nome, categoria_id, fornecedor_id, preco_custo, preco_venda,"
            " estoque_atual, estoque_minimo) VALUES (?,?,?,?,?,?,?,?)",
            (sku, nome, cat_ids[cat], forn + 1, custo, venda, estoque, minimo)).lastrowid
        movs = [(pid,) + m[1:] if m[0] == sku else m for m in movs]

    movs.sort(key=lambda m: m[3])  # ordem cronológica, como num sistema real
    db.executemany(
        "INSERT INTO movimentacoes (produto_id, tipo, quantidade, data, usuario_id, observacao)"
        " VALUES (?,?,?,?,?,?)", movs)
    db.execute("INSERT INTO logs (usuario_id, acao, detalhe) VALUES (1, 'seed', ?)",
               (f"{len(produtos)} produtos, {len(movs)} movimentações, {dias} dias",))
    db.commit()
    return len(produtos), len(movs)
