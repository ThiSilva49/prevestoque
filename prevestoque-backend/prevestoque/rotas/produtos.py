from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..auth import login_obrigatorio, perfil_minimo
from ..db import get_db
from ..servicos.auditoria import registrar_log
from ..servicos.compras import calcular_sugestao
from ..servicos.estoque import vendas_diarias
from ..servicos.previsao import previsao_produto

bp = Blueprint("produtos", __name__, url_prefix="/produtos")

POR_PAGINA = 15


@bp.route("/")
@login_obrigatorio
def lista():
    db = get_db()
    busca = request.args.get("q", "").strip()
    categoria = request.args.get("categoria", "")
    situacao = request.args.get("situacao", "ativos")
    pagina = max(1, request.args.get("pagina", 1, type=int))

    where, params = ["1=1"], []
    if busca:
        where.append("(p.nome LIKE ? OR p.sku LIKE ?)")
        params += [f"%{busca}%", f"%{busca}%"]
    if categoria:
        where.append("p.categoria_id = ?")
        params.append(categoria)
    if situacao == "ativos":
        where.append("p.ativo = 1")
    elif situacao == "alerta":
        where.append("p.ativo = 1 AND p.estoque_atual <= p.estoque_minimo")
    elif situacao == "inativos":
        where.append("p.ativo = 0")
    sql_where = " WHERE " + " AND ".join(where)

    total = db.execute("SELECT COUNT(*) FROM produtos p" + sql_where, params).fetchone()[0]
    itens = db.execute(
        "SELECT p.*, c.nome AS categoria, f.nome AS fornecedor FROM produtos p"
        " LEFT JOIN categorias c ON c.id = p.categoria_id LEFT JOIN fornecedores f ON f.id = p.fornecedor_id"
        + sql_where + " ORDER BY p.nome LIMIT ? OFFSET ?",
        params + [POR_PAGINA, (pagina - 1) * POR_PAGINA]).fetchall()
    categorias = db.execute("SELECT * FROM categorias ORDER BY nome").fetchall()
    paginas = max(1, -(-total // POR_PAGINA))
    return render_template("produtos/lista.html", itens=itens, categorias=categorias, total=total,
                           pagina=pagina, paginas=paginas, busca=busca, categoria=categoria, situacao=situacao)


@bp.route("/<int:pid>")
@login_obrigatorio
def detalhe(pid):
    db = get_db()
    p = db.execute(
        "SELECT p.*, c.nome AS categoria, f.nome AS fornecedor, COALESCE(f.prazo_entrega_dias, 7) AS prazo"
        " FROM produtos p LEFT JOIN categorias c ON c.id = p.categoria_id"
        " LEFT JOIN fornecedores f ON f.id = p.fornecedor_id WHERE p.id = ?", (pid,)).fetchone()
    if p is None:
        abort(404)
    historico = vendas_diarias(db, 120, pid)
    prev = previsao_produto(db, pid)
    sugestao = None
    if prev:
        sugestao = calcular_sugestao(p["estoque_atual"], prev["previsao"], p["prazo"], prev["sigma"],
                                     p["estoque_minimo"])
    movs = db.execute(
        "SELECT m.*, u.nome AS usuario FROM movimentacoes m LEFT JOIN usuarios u ON u.id = m.usuario_id"
        " WHERE m.produto_id = ? ORDER BY m.data DESC, m.id DESC LIMIT 15", (pid,)).fetchall()
    return render_template("produtos/detalhe.html", p=p, historico=historico, prev=prev,
                           sugestao=sugestao, movs=movs)


def _validar(form, db, pid=None):
    erros = []
    dados = {k: form.get(k, "").strip() for k in
             ("sku", "nome", "categoria_id", "fornecedor_id", "preco_custo", "preco_venda", "estoque_minimo")}
    dados["sku"] = dados["sku"].upper()
    if not dados["sku"] or not dados["nome"]:
        erros.append("SKU e nome são obrigatórios.")
    try:
        dados["preco_custo"] = float(dados["preco_custo"].replace(",", "."))
        dados["preco_venda"] = float(dados["preco_venda"].replace(",", "."))
        if dados["preco_custo"] < 0 or dados["preco_venda"] < 0:
            erros.append("Preços não podem ser negativos.")
        elif dados["preco_venda"] < dados["preco_custo"]:
            erros.append("O preço de venda não pode ser menor que o preço de custo.")
    except ValueError:
        erros.append("Preços inválidos.")
    try:
        dados["estoque_minimo"] = int(dados["estoque_minimo"] or 0)
        if dados["estoque_minimo"] < 0:
            erros.append("Estoque mínimo não pode ser negativo.")
    except ValueError:
        erros.append("Estoque mínimo inválido.")
    dup = db.execute("SELECT id FROM produtos WHERE sku = ? AND id IS NOT ?", (dados["sku"], pid)).fetchone()
    if dup:
        erros.append("Já existe um produto com este SKU.")
    dados["categoria_id"] = dados["categoria_id"] or None
    dados["fornecedor_id"] = dados["fornecedor_id"] or None
    return dados, erros


@bp.route("/novo", methods=("GET", "POST"))
@bp.route("/<int:pid>/editar", methods=("GET", "POST"))
@perfil_minimo("gerente")
def form(pid=None):
    db = get_db()
    p = None
    if pid is not None:
        p = db.execute("SELECT * FROM produtos WHERE id = ?", (pid,)).fetchone()
        if p is None:
            abort(404)
    if request.method == "POST":
        dados, erros = _validar(request.form, db, pid)
        if erros:
            for e in erros:
                flash(e, "danger")
        else:
            campos = ("sku", "nome", "categoria_id", "fornecedor_id", "preco_custo", "preco_venda", "estoque_minimo")
            valores = [dados[c] for c in campos]
            if pid is None:
                pid = db.execute(f"INSERT INTO produtos ({', '.join(campos)}) VALUES ({', '.join('?' * len(campos))})",
                                 valores).lastrowid
                acao = "produto_criado"
            else:
                db.execute(f"UPDATE produtos SET {', '.join(c + ' = ?' for c in campos)} WHERE id = ?",
                           valores + [pid])
                acao = "produto_editado"
            db.commit()
            registrar_log(db, g.usuario["id"], acao, dados["sku"])
            flash("Produto salvo com sucesso.", "success")
            return redirect(url_for("produtos.detalhe", pid=pid))
    return render_template("produtos/form.html", p=p or request.form,
                           categorias=db.execute("SELECT * FROM categorias ORDER BY nome").fetchall(),
                           fornecedores=db.execute("SELECT * FROM fornecedores ORDER BY nome").fetchall(),
                           editando=pid is not None)


@bp.route("/<int:pid>/ativo", methods=("POST",))
@perfil_minimo("gerente")
def alternar_ativo(pid):
    db = get_db()
    p = db.execute("SELECT * FROM produtos WHERE id = ?", (pid,)).fetchone()
    if p is None:
        abort(404)
    db.execute("UPDATE produtos SET ativo = ? WHERE id = ?", (0 if p["ativo"] else 1, pid))
    db.commit()
    registrar_log(db, g.usuario["id"], "produto_desativado" if p["ativo"] else "produto_reativado", p["sku"])
    flash("Produto " + ("desativado." if p["ativo"] else "reativado."), "info")
    return redirect(url_for("produtos.detalhe", pid=pid))
