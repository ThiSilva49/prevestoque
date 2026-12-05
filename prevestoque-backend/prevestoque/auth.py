"""Autenticação, sessão e controle de acesso por perfil."""

import functools

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from .db import get_db
from .servicos.auditoria import registrar_log

bp = Blueprint("auth", __name__)

# Hierarquia de perfis: quem tem nível maior pode tudo o que os menores podem.
NIVEIS = {"operador": 1, "gerente": 2, "admin": 3}
NOMES_PERFIS = {"operador": "Operador", "gerente": "Gerente", "admin": "Administrador"}


@bp.before_app_request
def carregar_usuario():
    uid = session.get("usuario_id")
    g.usuario = None
    if uid is not None:
        u = get_db().execute("SELECT * FROM usuarios WHERE id = ? AND ativo = 1", (uid,)).fetchone()
        if u is None:
            session.clear()
        g.usuario = u


def pode(perfil_minimo):
    return g.get("usuario") is not None and NIVEIS[g.usuario["perfil"]] >= NIVEIS[perfil_minimo]


def login_obrigatorio(view):
    @functools.wraps(view)
    def envolvida(**kwargs):
        if g.usuario is None:
            if request.path.startswith("/api/"):
                return {"erro": "autenticação necessária"}, 401
            return redirect(url_for("auth.login", proximo=request.path))
        return view(**kwargs)
    return envolvida


def perfil_minimo(perfil):
    def decorador(view):
        @functools.wraps(view)
        @login_obrigatorio
        def envolvida(**kwargs):
            if not pode(perfil):
                abort(403)
            return view(**kwargs)
        return envolvida
    return decorador


@bp.route("/login", methods=("GET", "POST"))
def login():
    if g.usuario is not None:
        return redirect(url_for("painel.inicio"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        db = get_db()
        u = db.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
        if u is None or not check_password_hash(u["senha_hash"], senha):
            registrar_log(db, None, "login_falhou", email)
            flash("E-mail ou senha incorretos.", "danger")
        elif not u["ativo"]:
            flash("Usuário desativado. Procure o administrador.", "warning")
        else:
            session.clear()
            session["usuario_id"] = u["id"]
            registrar_log(db, u["id"], "login", u["email"])
            proximo = request.args.get("proximo", "")
            if not proximo.startswith("/") or proximo.startswith("//"):
                proximo = url_for("painel.inicio")
            return redirect(proximo)
    return render_template("login.html")


@bp.route("/logout")
def logout():
    if g.usuario is not None:
        registrar_log(get_db(), g.usuario["id"], "logout", g.usuario["email"])
    session.clear()
    return redirect(url_for("auth.login"))
