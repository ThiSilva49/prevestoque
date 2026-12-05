"""API REST (JSON). Usa a mesma sessão do sistema web e exige login."""

from flask import Blueprint, g, jsonify, request

from ..auth import login_obrigatorio, pode
from ..db import get_db
from ..servicos.compras import sugestoes_de_compra
from ..servicos.estoque import RegraNegocioError, indicadores, registrar_movimentacao
from ..servicos.previsao import previsao_produto

bp = Blueprint("api", __name__, url_prefix="/api")


def _proibido():
    return jsonify(erro="seu perfil não tem permissão para este recurso"), 403


@bp.route("/indicadores")
@login_obrigatorio
def api_indicadores():
    return jsonify(indicadores(get_db()))


@bp.route("/produtos")
@login_obrigatorio
def api_produtos():
    q = request.args.get("q", "")
    linhas = get_db().execute(
        "SELECT id, sku, nome, estoque_atual, estoque_minimo, preco_venda FROM produtos"
        " WHERE ativo = 1 AND (nome LIKE ? OR sku LIKE ?) ORDER BY nome", (f"%{q}%", f"%{q}%")).fetchall()
    return jsonify([dict(l) | {"em_alerta": l["estoque_atual"] <= l["estoque_minimo"]} for l in linhas])


@bp.route("/produtos/<int:pid>/previsao")
@login_obrigatorio
def api_previsao(pid):
    prev = previsao_produto(get_db(), pid)
    if prev is None:
        return jsonify(erro="sem previsão para este produto"), 404
    return jsonify({k: prev[k] for k in
                    ("produto_id", "gerado_em", "datas", "previsao", "mae_modelo", "mae_baseline", "modo")})


@bp.route("/compras/sugestoes")
@login_obrigatorio
def api_sugestoes():
    if not pode("gerente"):
        return _proibido()
    campos = ("produto_id", "sku", "nome", "estoque_atual", "quantidade", "status", "ponto_pedido", "custo")
    return jsonify([{k: i[k] for k in campos} for i in sugestoes_de_compra(get_db()) if i["quantidade"] > 0])


@bp.route("/movimentacoes", methods=("POST",))
@login_obrigatorio
def api_movimentar():
    if not request.is_json:
        return jsonify(erro="envie JSON (Content-Type: application/json)"), 415
    d = request.get_json(silent=True) or {}
    try:
        mid, saldo = registrar_movimentacao(get_db(), d.get("produto_id"), d.get("tipo"), d.get("quantidade"),
                                            g.usuario, d.get("data"), d.get("observacao", "") or "")
    except RegraNegocioError as e:
        return jsonify(erro=str(e)), 422
    return jsonify(id=mid, saldo=saldo), 201
