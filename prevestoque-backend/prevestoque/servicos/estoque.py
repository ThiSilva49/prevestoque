"""Regras de negócio do estoque."""

from datetime import date, timedelta

from .auditoria import registrar_log

TIPOS = {"entrada": "Entrada", "saida": "Saída (venda)", "ajuste": "Ajuste de inventário"}


class RegraNegocioError(Exception):
    """Operação recusada por violar uma regra de negócio."""


def registrar_movimentacao(db, produto_id, tipo, quantidade, usuario, data=None, observacao=""):
    """Registra entrada, saída ou ajuste e atualiza o saldo do produto numa única transação.

    Regras:
    - tipo precisa ser entrada, saida ou ajuste;
    - entrada e saída exigem quantidade inteira positiva;
    - ajuste aceita valor positivo ou negativo, diferente de zero, e só pode ser feito
      por gerente ou administrador (exige justificativa);
    - o saldo nunca pode ficar negativo;
    - produto inativo não recebe movimentações;
    - a data não pode estar no futuro.
    """
    if tipo not in TIPOS:
        raise RegraNegocioError("Tipo de movimentação inválido.")
    try:
        quantidade = int(quantidade)
    except (TypeError, ValueError):
        raise RegraNegocioError("Quantidade deve ser um número inteiro.")
    if tipo in ("entrada", "saida") and quantidade <= 0:
        raise RegraNegocioError("Quantidade deve ser maior que zero.")
    if tipo == "ajuste":
        if quantidade == 0:
            raise RegraNegocioError("O ajuste precisa ser diferente de zero.")
        if usuario["perfil"] not in ("gerente", "admin"):
            raise RegraNegocioError("Somente gerentes e administradores podem fazer ajustes.")
        if not (observacao or "").strip():
            raise RegraNegocioError("Informe a justificativa do ajuste.")

    data = data or date.today().isoformat()
    try:
        d = date.fromisoformat(data)
    except ValueError:
        raise RegraNegocioError("Data inválida.")
    if d > date.today():
        raise RegraNegocioError("Não é permitido registrar movimentações no futuro.")

    produto = db.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    if produto is None:
        raise RegraNegocioError("Produto não encontrado.")
    if not produto["ativo"]:
        raise RegraNegocioError("Produto inativo não pode ser movimentado.")

    delta = {"entrada": quantidade, "saida": -quantidade, "ajuste": quantidade}[tipo]
    novo_saldo = produto["estoque_atual"] + delta
    if novo_saldo < 0:
        raise RegraNegocioError(
            f"Estoque insuficiente: saldo atual {produto['estoque_atual']}, operação {delta:+d}.")

    with db:
        db.execute("UPDATE produtos SET estoque_atual = ? WHERE id = ?", (novo_saldo, produto_id))
        cur = db.execute(
            "INSERT INTO movimentacoes (produto_id, tipo, quantidade, data, usuario_id, observacao)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (produto_id, tipo, quantidade, d.isoformat(), usuario["id"], observacao.strip() or None),
        )
    registrar_log(db, usuario["id"], f"mov_{tipo}", f"{produto['sku']} {delta:+d} → saldo {novo_saldo}")
    return cur.lastrowid, novo_saldo


def produtos_em_alerta(db):
    return db.execute(
        "SELECT p.*, c.nome AS categoria FROM produtos p LEFT JOIN categorias c ON c.id = p.categoria_id"
        " WHERE p.ativo = 1 AND p.estoque_atual <= p.estoque_minimo ORDER BY p.estoque_atual - p.estoque_minimo"
    ).fetchall()


def indicadores(db):
    hoje = date.today()
    ini30 = (hoje - timedelta(days=30)).isoformat()
    ini60 = (hoje - timedelta(days=60)).isoformat()
    r = db.execute(
        "SELECT COUNT(*) AS n, COALESCE(SUM(estoque_atual * preco_custo), 0) AS valor"
        " FROM produtos WHERE ativo = 1").fetchone()
    vendas = db.execute(
        "SELECT COALESCE(SUM(CASE WHEN m.data > ? THEN m.quantidade * p.preco_venda END), 0) AS atual,"
        "       COALESCE(SUM(CASE WHEN m.data <= ? AND m.data > ? THEN m.quantidade * p.preco_venda END), 0) AS anterior"
        " FROM movimentacoes m JOIN produtos p ON p.id = m.produto_id"
        " WHERE m.tipo = 'saida' AND m.data > ?", (ini30, ini30, ini60, ini60)).fetchone()
    variacao = None
    if vendas["anterior"]:
        variacao = (vendas["atual"] - vendas["anterior"]) / vendas["anterior"] * 100
    return {
        "produtos": r["n"],
        "valor_estoque": r["valor"],
        "alertas": len(produtos_em_alerta(db)),
        "faturamento_30d": vendas["atual"],
        "variacao_30d": variacao,
    }


def vendas_diarias(db, dias=90, produto_id=None):
    ini = (date.today() - timedelta(days=dias)).isoformat()
    filtro, params = "", [ini]
    if produto_id is not None:
        filtro, params = " AND produto_id = ?", [ini, produto_id]
    linhas = db.execute(
        "SELECT data, SUM(quantidade) AS q FROM movimentacoes WHERE tipo = 'saida' AND data > ?"
        + filtro + " GROUP BY data ORDER BY data", params).fetchall()
    return [(l["data"], l["q"]) for l in linhas]
