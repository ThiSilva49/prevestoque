"""Telas do componente de IA: previsões, sugestão de compra e benchmark de desempenho."""

import csv
import io
import os

from flask import Blueprint, Response, flash, g, redirect, render_template, request, url_for

from nucleo import modos_disponiveis
from nucleo.parametros import HORIZONTE_PADRAO, LAMBDAS, NOMES_FEATURES

from ..auth import perfil_minimo
from ..db import get_db
from ..servicos.compras import sugestoes_de_compra
from ..servicos.previsao import (DadosInsuficientesError, executar_benchmark, gerar_previsoes,
                                 ultimas_previsoes)

bp = Blueprint("ia", __name__, url_prefix="/ia")


@bp.route("/previsoes", methods=("GET", "POST"))
@perfil_minimo("gerente")
def previsoes():
    db = get_db()
    modos = modos_disponiveis()
    if request.method == "POST":
        modo = request.form.get("modo", "numpy_lote")
        if modo not in modos:
            flash("Modo de processamento indisponível.", "danger")
        else:
            try:
                n, seg = gerar_previsoes(db, g.usuario, modo)
                flash(f"Previsões geradas para {n} produtos em {seg:.2f} s ({modos[modo]}).", "success")
            except DadosInsuficientesError as e:
                flash(str(e), "warning")
        return redirect(url_for("ia.previsoes"))
    itens = ultimas_previsoes(db)
    resumo = None
    if itens:
        mae_m = sum(i["mae_modelo"] for i in itens)
        mae_b = sum(i["mae_baseline"] for i in itens)
        resumo = {
            "n": len(itens),
            "ganho": (1 - mae_m / mae_b) * 100 if mae_b else 0,
            "vence": sum(1 for i in itens if i["mae_modelo"] < i["mae_baseline"]),
            "gerado_em": max(i["gerado_em"] for i in itens),
            "modo": itens[0]["modo"],
        }
    return render_template("ia/previsoes.html", itens=itens, resumo=resumo, modos=modos,
                           horizonte=HORIZONTE_PADRAO, lambdas=LAMBDAS, features=NOMES_FEATURES)


@bp.route("/compras")
@perfil_minimo("gerente")
def compras():
    itens = sugestoes_de_compra(get_db())
    if request.args.get("formato") == "csv":
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["SKU", "Produto", "Fornecedor", "Estoque", "Ponto de pedido", "Qtd sugerida", "Custo", "Status"])
        for i in itens:
            if i["quantidade"] > 0:
                w.writerow([i["sku"], i["nome"], i["fornecedor"], i["estoque_atual"], round(i["ponto_pedido"]),
                            i["quantidade"], f"{i['custo']:.2f}".replace(".", ","), i["status"]])
        return Response("﻿" + buf.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=pedido_de_compra.csv"})
    total = sum(i["custo"] for i in itens)
    return render_template("ia/compras.html", itens=itens, total=total,
                           urgentes=sum(1 for i in itens if i["status"] == "urgente"))


@bp.route("/benchmark", methods=("GET", "POST"))
@perfil_minimo("gerente")
def benchmark():
    db = get_db()
    modos = modos_disponiveis()
    if request.method == "POST":
        escolhidos = [m for m in request.form.getlist("modos") if m in modos]
        n = request.form.get("n_produtos", 12, type=int)
        n = max(1, min(n, 200))
        if not escolhidos:
            flash("Escolha pelo menos um modo.", "warning")
        else:
            try:
                lote, div = executar_benchmark(db, g.usuario, escolhidos, n)
                flash(f"Benchmark concluído. Diferença máxima entre os motores: {div:.1e} "
                      "(resultados idênticos).", "success")
                return redirect(url_for("ia.benchmark", lote=lote))
            except DadosInsuficientesError as e:
                flash(str(e), "warning")
        return redirect(url_for("ia.benchmark"))

    lote = request.args.get("lote") or (db.execute(
        "SELECT lote FROM benchmarks ORDER BY id DESC LIMIT 1").fetchone() or [None])[0]
    atual = db.execute("SELECT * FROM benchmarks WHERE lote = ? ORDER BY segundos DESC", (lote,)).fetchall()
    historico = db.execute(
        "SELECT lote, MIN(executado_em) AS em, MAX(n_produtos) AS n, COUNT(*) AS modos, MAX(speedup) AS melhor"
        " FROM benchmarks GROUP BY lote ORDER BY em DESC LIMIT 10").fetchall()
    n_ativos = db.execute("SELECT COUNT(*) FROM produtos WHERE ativo = 1").fetchone()[0]
    return render_template("ia/benchmark.html", atual=atual, historico=historico, modos=modos,
                           nucleos=os.cpu_count(), n_ativos=n_ativos, lote=lote,
                           gpu="gpu_lote" in modos)
