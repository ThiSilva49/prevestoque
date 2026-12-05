"""Despacho entre os motores de execução e execução paralela."""

import math
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import modelo_lote, modelo_numpy, modelo_python

MODOS = {
    "python_puro": "Python puro (sequencial)",
    "numpy": "NumPy vetorizado (sequencial)",
    "numpy_paralelo": "NumPy + multiprocessamento (todos os núcleos)",
    "numpy_lote": "NumPy em lote (todos os produtos de uma vez)",
    "gpu_lote": "GPU com CuPy/CUDA (em lote)",
}


def _cupy():
    try:
        import cupy  # noqa: F401
        if cupy.cuda.runtime.getDeviceCount() > 0:
            return cupy
    except Exception:
        pass
    return None


def modos_disponiveis():
    modos = dict(MODOS)
    if _cupy() is None:
        modos.pop("gpu_lote")
    return modos


def _tarefa_numpy(args):
    pid, y, ord0, horizonte = args
    return pid, modelo_numpy.processar_serie(y, ord0, horizonte)


def processar(series, ord0, horizonte, modo="numpy_lote", workers=None):
    """Processa várias séries alinhadas no tempo.

    series: dict {id_produto: lista de vendas diárias}, todas do mesmo tamanho,
            começando na data cujo ordinal é ``ord0``.
    Retorna (resultados, segundos) onde resultados = {id_produto: dict}.
    """
    if modo not in MODOS:
        raise ValueError(f"Modo desconhecido: {modo}")
    ids = list(series)
    inicio = time.perf_counter()

    if modo == "python_puro":
        res = {pid: modelo_python.processar_serie(series[pid], ord0, horizonte) for pid in ids}
    elif modo == "numpy":
        res = {pid: modelo_numpy.processar_serie(series[pid], ord0, horizonte) for pid in ids}
    elif modo == "numpy_paralelo":
        workers = workers or os.cpu_count() or 2
        tarefas = [(pid, np.asarray(series[pid], float), ord0, horizonte) for pid in ids]
        bloco = max(1, math.ceil(len(tarefas) / (workers * 2)))
        with ProcessPoolExecutor(max_workers=workers) as pool:
            res = dict(pool.map(_tarefa_numpy, tarefas, chunksize=bloco))
    else:
        xp = np if modo == "numpy_lote" else _cupy()
        if xp is None:
            raise RuntimeError("Nenhuma GPU compatível com CUDA/CuPy foi encontrada.")
        Y = np.array([series[pid] for pid in ids], dtype=float)
        lista = modelo_lote.processar_lote(xp, xp.asarray(Y), ord0, horizonte)
        res = dict(zip(ids, lista))

    return res, time.perf_counter() - inicio
