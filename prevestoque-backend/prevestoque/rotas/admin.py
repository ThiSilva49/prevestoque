"""Administração: usuários e trilha de auditoria (logs)."""

import re
import sqlite3

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from ..auth import NIVEIS, perfil_minimo
from ..db import get_db
from ..servicos.auditoria import registrar_log

bp = Blueprint("admin", __name__, url_prefix="/admin")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@bp.route("/usuarios")
@perfil_minimo("admin")
def usuarios():
    itens = get_db().execute("SELECT * FROM usuarios ORDER BY ativo DESC, nome").fetchall()
    return render_template("admin/usuarios.html", itens=itens)


@bp.route("/usuarios/novo", methods=("GET", "POST"))
@bp.route("/usuarios/<int:uid>", methods=("GET", "POST"))
@perfil_minimo("admin")
def usuario(uid=None):
    db = get_db()
    u = None
    if uid is not None:
        u = db.execute("SELECT * FROM usuarios WHERE id = ?", (uid,)).fetchone()
        if u is None:
            abort(404)
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        perfil = request.form.get("perfil", "")
        senha = request.form.get("senha", "")
        ativo = 1 if request.form.get("ativo") else 0
        erros = []
        if not nome:
            erros.append("Informe o nome.")
        if not EMAIL_RE.match(email):
            erros.append("E-mail inválido.")
        if perfil not in NIVEIS:
            erros.append("Perfil inválido.")
        if (uid is None or senha) and len(senha) < 6:
            erros.append("A senha deve ter pelo menos 6 caracteres.")
        if uid == g.usuario["id"] and (not ativo or perfil != "admin"):
            erros.append("Você não pode desativar nem rebaixar o seu próprio usuário.")
        if not erros:
            try:
                if uid is None:
                    db.execute("INSERT INTO usuarios (nome, email, senha_hash, perfil, ativo) VALUES (?,?,?,?,?)",
                               (nome, email, generate_password_hash(senha), perfil, ativo))
                else:
                    db.execute("UPDATE usuarios SET nome=?, email=?, perfil=?, ativo=? WHERE id=?",
                               (nome, email, perfil, ativo, uid))
                    if senha:
                        db.execute("UPDATE usuarios SET senha_hash=? WHERE id=?", (generate_password_hash(senha), uid))
                db.commit()
                registrar_log(db, g.usuario["id"], "usuario_salvo", f"{email} ({perfil})")
                flash("Usuário salvo.", "success")
                return redirect(url_for("admin.usuarios"))
            except sqlite3.IntegrityError:
                erros.append("Já existe um usuário com esse e-mail.")
        for e in erros:
            flash(e, "danger")
        u = request.form
    return render_template("admin/usuario_form.html", u=u, uid=uid)


@bp.route("/logs")
@perfil_minimo("admin")
def logs():
    acao = request.args.get("acao", "")
    pagina = max(1, request.args.get("pagina", 1, type=int))
    db = get_db()
    w, p = ("WHERE l.acao = ?", [acao]) if acao else ("", [])
    total = db.execute(f"SELECT COUNT(*) FROM logs l {w}", p).fetchone()[0]
    itens = db.execute(
        f"SELECT l.*, u.nome AS usuario FROM logs l LEFT JOIN usuarios u ON u.id = l.usuario_id {w}"
        " ORDER BY l.id DESC LIMIT 30 OFFSET ?", p + [(pagina - 1) * 30]).fetchall()
    acoes = [r[0] for r in db.execute("SELECT DISTINCT acao FROM logs ORDER BY acao")]
    return render_template("admin/logs.html", itens=itens, acoes=acoes, acao=acao, pagina=pagina,
                           paginas=max(1, -(-total // 30)))
