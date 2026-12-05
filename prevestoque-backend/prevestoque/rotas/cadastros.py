"""Cadastros auxiliares: categorias e fornecedores."""

import sqlite3

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..auth import perfil_minimo
from ..db import get_db
from ..servicos.auditoria import registrar_log

bp = Blueprint("cadastros", __name__, url_prefix="/cadastros")


@bp.route("/fornecedores")
@perfil_minimo("gerente")
def fornecedores():
    itens = get_db().execute(
        "SELECT f.*, (SELECT COUNT(*) FROM produtos p WHERE p.fornecedor_id = f.id AND p.ativo = 1) AS n_produtos"
        " FROM fornecedores f ORDER BY f.nome").fetchall()
    return render_template("cadastros/fornecedores.html", itens=itens)


@bp.route("/fornecedores/novo", methods=("GET", "POST"))
@bp.route("/fornecedores/<int:fid>", methods=("GET", "POST"))
@perfil_minimo("gerente")
def fornecedor(fid=None):
    db = get_db()
    f = None
    if fid is not None:
        f = db.execute("SELECT * FROM fornecedores WHERE id = ?", (fid,)).fetchone()
        if f is None:
            abort(404)
    if request.method == "POST":
        d = {k: request.form.get(k, "").strip() for k in ("nome", "cnpj", "telefone", "email", "prazo_entrega_dias")}
        try:
            prazo = int(d["prazo_entrega_dias"])
        except ValueError:
            prazo = 0
        if not d["nome"]:
            flash("Informe o nome do fornecedor.", "danger")
        elif not 1 <= prazo <= 30:
            flash("O prazo de entrega deve ficar entre 1 e 30 dias.", "danger")
        else:
            valores = (d["nome"], d["cnpj"] or None, d["telefone"] or None, d["email"] or None, prazo)
            if fid is None:
                db.execute("INSERT INTO fornecedores (nome, cnpj, telefone, email, prazo_entrega_dias)"
                           " VALUES (?,?,?,?,?)", valores)
            else:
                db.execute("UPDATE fornecedores SET nome=?, cnpj=?, telefone=?, email=?, prazo_entrega_dias=?"
                           " WHERE id=?", valores + (fid,))
            db.commit()
            registrar_log(db, g.usuario["id"], "fornecedor_salvo", d["nome"])
            flash("Fornecedor salvo.", "success")
            return redirect(url_for("cadastros.fornecedores"))
        f = request.form
    return render_template("cadastros/fornecedor_form.html", f=f)


@bp.route("/categorias", methods=("GET", "POST"))
@perfil_minimo("gerente")
def categorias():
    db = get_db()
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if not nome:
            flash("Informe o nome da categoria.", "danger")
        else:
            try:
                db.execute("INSERT INTO categorias (nome) VALUES (?)", (nome,))
                db.commit()
                registrar_log(db, g.usuario["id"], "categoria_criada", nome)
                flash("Categoria criada.", "success")
            except sqlite3.IntegrityError:
                flash("Já existe uma categoria com esse nome.", "danger")
        return redirect(url_for("cadastros.categorias"))
    itens = db.execute(
        "SELECT c.*, (SELECT COUNT(*) FROM produtos p WHERE p.categoria_id = c.id) AS n_produtos"
        " FROM categorias c ORDER BY c.nome").fetchall()
    return render_template("cadastros/categorias.html", itens=itens)


@bp.route("/categorias/<int:cid>/excluir", methods=("POST",))
@perfil_minimo("gerente")
def excluir_categoria(cid):
    db = get_db()
    em_uso = db.execute("SELECT COUNT(*) FROM produtos WHERE categoria_id = ?", (cid,)).fetchone()[0]
    if em_uso:
        flash("Não é possível excluir: há produtos nesta categoria.", "danger")
    else:
        db.execute("DELETE FROM categorias WHERE id = ?", (cid,))
        db.commit()
        registrar_log(db, g.usuario["id"], "categoria_excluida", cid)
        flash("Categoria excluída.", "info")
    return redirect(url_for("cadastros.categorias"))
