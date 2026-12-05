"""PrevEstoque — gestão de estoque com previsão de demanda por IA."""

import os
import secrets

from flask import Flask, abort, render_template, request, session

from . import db as banco


def create_app(config=None):
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    frontend = os.environ.get("PREVESTOQUE_FRONTEND_DIR", os.path.abspath(os.path.join(raiz, "..", "prevestoque-frontend")))
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder=os.path.join(frontend, "templates"),
        static_folder=os.path.join(frontend, "static"),
    )
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.update(
        SECRET_KEY=os.environ.get("PREVESTOQUE_SECRET") or _chave_persistente(app.instance_path),
        DATABASE=os.environ.get("PREVESTOQUE_DB", os.path.join(app.instance_path, "prevestoque.db")),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    )
    if config:
        app.config.update(config)

    banco.init_app(app)

    @app.before_request
    def verificar_csrf():
        # Formulários precisam do token da sessão; a API só aceita JSON (que formulários de
        # outros sites não conseguem enviar), por isso fica de fora desta verificação.
        if request.method == "POST" and app.config.get("CSRF_ATIVO", True) and not request.path.startswith("/api/"):
            token = session.get("csrf_token")
            if not token or not secrets.compare_digest(token, request.form.get("csrf_token", "")):
                abort(400, "Token CSRF inválido. Recarregue a página e tente novamente.")

    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        return session["csrf_token"]

    # global (e não context_processor) para funcionar também dentro de macros importadas
    app.jinja_env.globals["csrf_token"] = csrf_token

    from . import auth
    from .rotas import admin, api, cadastros, ia, movimentacoes, painel, produtos, relatorios
    for modulo in (auth, painel, produtos, movimentacoes, cadastros, ia, relatorios, admin, api):
        app.register_blueprint(modulo.bp)

    from .filtros import registrar_filtros
    registrar_filtros(app)

    @app.errorhandler(400)
    def requisicao_invalida(e):
        return render_template("erro.html", codigo=400, mensagem=e.description), 400

    @app.errorhandler(403)
    def proibido(_e):
        return render_template("erro.html", codigo=403,
                               mensagem="Seu perfil não tem permissão para acessar esta página."), 403

    @app.errorhandler(404)
    def nao_encontrado(_e):
        return render_template("erro.html", codigo=404, mensagem="Página não encontrada."), 404

    return app


def _chave_persistente(pasta):
    caminho = os.path.join(pasta, "secret_key")
    if not os.path.exists(caminho):
        with open(caminho, "w") as f:
            f.write(secrets.token_hex(32))
    with open(caminho) as f:
        return f.read().strip()
