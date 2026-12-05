from flask import Blueprint, render_template

from ..auth import login_obrigatorio
from ..db import get_db
from ..servicos.estoque import indicadores, produtos_em_alerta, vendas_diarias

bp = Blueprint("painel", __name__)


@bp.route("/")
@login_obrigatorio
def inicio():
    db = get_db()
    vendas = vendas_diarias(db, 90)
    por_categoria = db.execute(
        "SELECT c.nome, SUM(m.quantidade * p.preco_venda) AS total FROM movimentacoes m"
        " JOIN produtos p ON p.id = m.produto_id JOIN categorias c ON c.id = p.categoria_id"
        " WHERE m.tipo = 'saida' AND m.data > date('now', '-30 day') GROUP BY c.nome ORDER BY total DESC"
    ).fetchall()
    ultimas = db.execute(
        "SELECT m.*, p.nome, p.sku, u.nome AS usuario FROM movimentacoes m JOIN produtos p ON p.id = m.produto_id"
        " LEFT JOIN usuarios u ON u.id = m.usuario_id ORDER BY m.id DESC LIMIT 8").fetchall()
    return render_template(
        "painel.html", k=indicadores(db), alertas=produtos_em_alerta(db)[:8], ultimas=ultimas,
        vendas_labels=[d for d, _ in vendas], vendas_valores=[q for _, q in vendas],
        cat_labels=[r["nome"] for r in por_categoria], cat_valores=[round(r["total"], 2) for r in por_categoria])
