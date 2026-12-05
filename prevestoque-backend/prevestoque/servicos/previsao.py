"""Ponte entre o banco de dados e o núcleo computacional (nucleo/)."""

import json
import uuid
from datetime import date, timedelta

from nucleo import MODOS, processar
from nucleo.parametros import HORIZONTE_PADRAO, TAMANHO_MINIMO

from .auditoria import registrar_log


class DadosInsuficientesError(Exception):
    pass


def carregar_series(db, ids=None):
    """Monta as séries de vendas diárias (uma por produto ativo), todas alinhadas no tempo.

    Dias sem venda viram zero. A série vai da primeira venda registrada até o
    último dia com vendas. Retorna (series, ord0, data_final).
    """
    lim = db.execute("SELECT MIN(data) AS ini, MAX(data) AS fim FROM movimentacoes WHERE tipo = 'saida'").fetchone()
    if lim["ini"] is None:
        raise DadosInsuficientesError("Ainda não há vendas registradas.")
    ini, fim = date.fromisoformat(lim["ini"]), date.fromisoformat(lim["fim"])
    n = (fim - ini).days + 1
    if n < TAMANHO_MINIMO:
        raise DadosInsuficientesError(
            f"São necessários pelo menos {TAMANHO_MINIMO} dias de histórico (há {n}).")

    produtos = [r["id"] for r in db.execute("SELECT id FROM produtos WHERE ativo = 1 ORDER BY id")]
    if ids is not None:
        produtos = [p for p in produtos if p in set(ids)]
    series = {pid: [0.0] * n for pid in produtos}
    for r in db.execute(
            "SELECT produto_id, data, SUM(quantidade) AS q FROM movimentacoes"
            " WHERE tipo = 'saida' GROUP BY produto_id, data"):
        if r["produto_id"] in series:
            series[r["produto_id"]][(date.fromisoformat(r["data"]) - ini).days] = float(r["q"])
    return series, ini.toordinal(), fim


def gerar_previsoes(db, usuario, modo="numpy_lote", horizonte=HORIZONTE_PADRAO):
    series, ord0, fim = carregar_series(db)
    if not series:
        raise DadosInsuficientesError("Nenhum produto ativo para prever.")
    resultados, segundos = processar(series, ord0, horizonte, modo)
    with db:
        for pid, r in resultados.items():
            db.execute(
                "INSERT INTO previsoes (produto_id, data_base, horizonte_dias, previsao_json, demanda_total,"
                " mae_modelo, mae_baseline, sigma, lambda_ridge, modo) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (pid, fim.isoformat(), horizonte, json.dumps([round(v, 3) for v in r["previsao"]]),
                 sum(r["previsao"]), r["mae_modelo"], r["mae_baseline"], r["sigma"], r["lambda"], modo))
    registrar_log(db, usuario["id"], "gerar_previsoes",
                  f"{len(resultados)} produtos, modo={modo}, {segundos:.2f}s")
    return len(resultados), segundos


def ultimas_previsoes(db):
    """Última previsão de cada produto ativo, com dados do produto e do fornecedor."""
    linhas = db.execute(
        "SELECT pv.*, p.sku, p.nome, p.estoque_atual, p.estoque_minimo, p.preco_custo,"
        "       COALESCE(f.prazo_entrega_dias, 7) AS prazo, f.nome AS fornecedor, c.nome AS categoria"
        " FROM previsoes pv"
        " JOIN produtos p ON p.id = pv.produto_id"
        " LEFT JOIN fornecedores f ON f.id = p.fornecedor_id"
        " LEFT JOIN categorias c ON c.id = p.categoria_id"
        " WHERE p.ativo = 1 AND pv.id = (SELECT MAX(id) FROM previsoes WHERE produto_id = p.id)"
        " ORDER BY p.nome").fetchall()
    out = []
    for l in linhas:
        d = dict(l)
        d["previsao"] = json.loads(l["previsao_json"])
        d["ganho"] = (1 - l["mae_modelo"] / l["mae_baseline"]) * 100 if l["mae_baseline"] else 0.0
        out.append(d)
    return out


def previsao_produto(db, produto_id):
    l = db.execute("SELECT * FROM previsoes WHERE produto_id = ? ORDER BY id DESC LIMIT 1",
                   (produto_id,)).fetchone()
    if l is None:
        return None
    d = dict(l)
    d["previsao"] = json.loads(l["previsao_json"])
    base = date.fromisoformat(l["data_base"])
    d["datas"] = [(base + timedelta(days=i + 1)).isoformat() for i in range(len(d["previsao"]))]
    return d


def executar_benchmark(db, usuario, modos, n_produtos, horizonte=HORIZONTE_PADRAO):
    """Roda o mesmo cálculo em vários motores e mede o tempo de cada um.

    Também confere se todos os motores chegaram ao mesmo resultado.
    """
    series, ord0, _ = carregar_series(db)
    ids = list(series)[:n_produtos]
    series = {i: series[i] for i in ids}
    n_dias = len(next(iter(series.values())))
    lote = uuid.uuid4().hex[:8]
    medidas, referencia, divergencia = [], None, 0.0
    for modo in modos:
        res, seg = processar(series, ord0, horizonte, modo)
        if referencia is None:
            referencia = res
        else:
            for pid in ids:
                for a, b in zip(res[pid]["previsao"], referencia[pid]["previsao"]):
                    divergencia = max(divergencia, abs(a - b))
        medidas.append((modo, seg))
    base = next((s for m, s in medidas if m == "python_puro"), medidas[0][1])
    with db:
        for modo, seg in medidas:
            db.execute(
                "INSERT INTO benchmarks (lote, modo, n_produtos, n_dias, segundos, speedup, usuario_id)"
                " VALUES (?,?,?,?,?,?,?)", (lote, modo, len(ids), n_dias, seg, base / seg, usuario["id"]))
    registrar_log(db, usuario["id"], "benchmark", f"lote={lote} produtos={len(ids)}")
    return lote, divergencia


def nome_modo(modo):
    return MODOS.get(modo, modo)
