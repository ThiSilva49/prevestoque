from datetime import date

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from ..auth import login_obrigatorio
from ..db import get_db
from ..servicos.estoque import RegraNegocioError, registrar_movimentacao

bp = Blueprint("movimentacoes", __name__, url_prefix="/movimentacoes")

POR_PAGINA = 25


@bp.route("/")
@login_obrigatorio
def lista():
    db = get_db()
    tipo = request.args.get("tipo", "")
    produto = request.args.get("produto", "")
    de = request.args.get("de", "")
    ate = request.args.get("ate", "")
    pagina = max(1, request.args.get("pagina", 1, type=int))
    where, params = ["1=1"], []
    if tipo:
        where.append("m.tipo = ?")
        params.append(tipo)
    if produto:
        where.append("(p.nome LIKE ? OR p.sku LIKE ?)")
        params += [f"%{produto}%"] * 2
    if de:
        where.append("m.data >= ?")
        params.append(de)
    if ate:
        where.append("m.data <= ?")
        params.append(ate)
    w = " WHERE " + " AND ".join(where)
    base = " FROM movimentacoes m JOIN produtos p ON p.id = m.produto_id LEFT JOIN usuarios u ON u.id = m.usuario_id"
    total = db.execute("SELECT COUNT(*)" + base + w, params).fetchone()[0]
    itens = db.execute("SELECT m.*, p.nome, p.sku, u.nome AS usuario" + base + w +
                       " ORDER BY m.data DESC, m.id DESC LIMIT ? OFFSET ?",
                       params + [POR_PAGINA, (pagina - 1) * POR_PAGINA]).fetchall()
    return render_template("movimentacoes/lista.html", itens=itens, total=total, pagina=pagina,
                           paginas=max(1, -(-total // POR_PAGINA)), filtros=request.args)


@bp.route("/nova", methods=("GET", "POST"))
@login_obrigatorio
def nova():
    db = get_db()
    if request.method == "POST":
        try:
            _, saldo = registrar_movimentacao(
                db, request.form.get("produto_id", type=int), request.form.get("tipo"),
                request.form.get("quantidade"), g.usuario, request.form.get("data") or None,
                request.form.get("observacao", ""))
            flash(f"Movimentação registrada. Novo saldo: {saldo}.", "success")
            return redirect(url_for("movimentacoes.nova", produto_id=request.form.get("produto_id")))
        except RegraNegocioError as e:
            flash(str(e), "danger")
    produtos = db.execute("SELECT id, sku, nome, estoque_atual FROM produtos WHERE ativo = 1 ORDER BY nome").fetchall()
    return render_template("movimentacoes/form.html", produtos=produtos, hoje=date.today().isoformat(),
                           selecionado=request.values.get("produto_id", type=int), form=request.form)
