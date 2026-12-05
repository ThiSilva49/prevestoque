import csv
import io
from datetime import date, timedelta

from flask import Blueprint, Response, render_template, request

from ..auth import perfil_minimo
from ..db import get_db

bp = Blueprint("relatorios", __name__, url_prefix="/relatorios")


def _periodo():
    hoje = date.today()
    de = request.args.get("de") or (hoje - timedelta(days=90)).isoformat()
    ate = request.args.get("ate") or hoje.isoformat()
    return de, ate


@bp.route("/")
@perfil_minimo("gerente")
def inicio():
    db = get_db()
    de, ate = _periodo()
    mensal = db.execute(
        "SELECT substr(m.data, 1, 7) AS mes, SUM(m.quantidade * p.preco_venda) AS receita,"
        "       SUM(m.quantidade * (p.preco_venda - p.preco_custo)) AS margem"
        " FROM movimentacoes m JOIN produtos p ON p.id = m.produto_id"
        " WHERE m.tipo = 'saida' AND m.data >= date('now', '-12 months') GROUP BY mes ORDER BY mes").fetchall()
    ranking = _ranking(db, de, ate)
    curva = _curva_abc(ranking)
    return render_template("relatorios.html", de=de, ate=ate, mensal=mensal, ranking=ranking[:15],
                           curva=curva, totais={
                               "receita": sum(r["receita"] for r in ranking),
                               "margem": sum(r["margem"] for r in ranking),
                               "itens": sum(r["quantidade"] for r in ranking)})


def _ranking(db, de, ate):
    return [dict(r) for r in db.execute(
        "SELECT p.sku, p.nome, c.nome AS categoria, SUM(m.quantidade) AS quantidade,"
        "       SUM(m.quantidade * p.preco_venda) AS receita,"
        "       SUM(m.quantidade * (p.preco_venda - p.preco_custo)) AS margem"
        " FROM movimentacoes m JOIN produtos p ON p.id = m.produto_id LEFT JOIN categorias c ON c.id = p.categoria_id"
        " WHERE m.tipo = 'saida' AND m.data BETWEEN ? AND ? GROUP BY p.id ORDER BY receita DESC", (de, ate))]


def _curva_abc(ranking):
    """Classificação ABC: A = 80% da receita, B = próximos 15%, C = restante."""
    total = sum(r["receita"] for r in ranking) or 1
    acumulado, contagem = 0.0, {"A": 0, "B": 0, "C": 0}
    for r in ranking:
        acumulado += r["receita"]
        r["classe"] = "A" if acumulado / total <= 0.80 else "B" if acumulado / total <= 0.95 else "C"
        r["participacao"] = r["receita"] / total * 100
        contagem[r["classe"]] += 1
    return contagem


@bp.route("/exportar")
@perfil_minimo("gerente")
def exportar():
    de, ate = _periodo()
    ranking = _ranking(get_db(), de, ate)
    _curva_abc(ranking)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["SKU", "Produto", "Categoria", "Quantidade", "Receita", "Margem", "Classe ABC"])
    for r in ranking:
        w.writerow([r["sku"], r["nome"], r["categoria"], r["quantidade"], f"{r['receita']:.2f}".replace(".", ","),
                    f"{r['margem']:.2f}".replace(".", ","), r["classe"]])
    return Response("﻿" + buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=vendas_{de}_{ate}.csv"})
