"""Motor vetorizado com NumPy.

Mesmo algoritmo do ``modelo_python``, mas as operações sobre linhas e
colunas viram operações de matriz executadas em código nativo (BLAS),
com somas acumuladas (cumsum) para as médias móveis em O(n).
"""

import numpy as np

from .parametros import HOLDOUT, LAMBDAS, MIN_HIST, N_DOBRAS, PASSO_CV

_DIAS = np.arange(1, 7)


def matriz_features(y, ord0, ts):
    """Monta, de uma vez, as variáveis para prever y[t] para cada t em ``ts``."""
    y = np.asarray(y, dtype=float)
    ts = np.asarray(ts)
    acum = np.concatenate(([0.0], np.cumsum(y)))
    ordinais = ord0 + ts
    dia_semana = (ordinais - 1) % 7
    angulo = 2 * np.pi * (ordinais % 365.25) / 365.25
    return np.column_stack([
        y[ts - 1], y[ts - 7], y[ts - 14],
        (acum[ts] - acum[ts - 7]) / 7,
        (acum[ts] - acum[ts - 28]) / 28,
        (dia_semana[:, None] == _DIAS[None, :]).astype(float),
        np.sin(angulo), np.cos(angulo),
        ts / 365.0,
    ])


def ajustar_ridge(X, y, lam):
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd[sd == 0] = 1.0
    Z = (X - mu) / sd
    ym = y.mean()
    A = Z.T @ Z + lam * np.eye(Z.shape[1])
    w = np.linalg.solve(A, Z.T @ (y - ym))
    return mu, sd, w, ym


def treinar(y, ord0, lam):
    ts = np.arange(MIN_HIST, len(y))
    return ajustar_ridge(matriz_features(y, ord0, ts), np.asarray(y, float)[ts], lam)


def prever_recursivo(modelo, y, ord0, horizonte):
    mu, sd, w, ym = modelo
    n = len(y)
    buf = np.empty(n + horizonte)
    buf[:n] = y
    for t in range(n, n + horizonte):
        x = matriz_features(buf[:t], ord0, [t])[0]
        buf[t] = max(0.0, float(((x - mu) / sd) @ w + ym))
    return buf[n:]


def mae(a, b):
    return float(np.mean(np.abs(np.asarray(a) - np.asarray(b))))


def processar_serie(y, ord0, horizonte):
    y = np.asarray(y, dtype=float)
    n = len(y)
    treino = y[: n - HOLDOUT]

    melhor_lam, melhor_erro = None, None
    for lam in LAMBDAS:
        erros = []
        for k in range(N_DOBRAS, 0, -1):
            corte = len(treino) - k * PASSO_CV
            m = treinar(treino[:corte], ord0, lam)
            p = prever_recursivo(m, treino[:corte], ord0, PASSO_CV)
            erros.append(mae(p, treino[corte:corte + PASSO_CV]))
        erro = float(np.mean(erros))
        if melhor_erro is None or erro < melhor_erro - 1e-9:
            melhor_lam, melhor_erro = lam, erro

    m = treinar(treino, ord0, melhor_lam)
    p = prever_recursivo(m, treino, ord0, HOLDOUT)
    real = y[n - HOLDOUT:]
    base = np.full(HOLDOUT, treino[-28:].mean())

    modelo_final = treinar(y, ord0, melhor_lam)
    previsao = prever_recursivo(modelo_final, y, ord0, horizonte)
    return {
        "lambda": melhor_lam,
        "erro_cv": melhor_erro,
        "mae_modelo": mae(p, real),
        "mae_baseline": mae(base, real),
        "sigma": float(np.std(p - real)),
        "previsao": [float(v) for v in previsao],
        "pesos": [float(v) for v in modelo_final[2]],
    }
