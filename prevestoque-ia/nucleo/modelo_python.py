"""Motor de referência em Python puro (sem NumPy).

É a versão "antes da otimização": usa apenas listas e laços. Serve como
linha de base do benchmark e como prova de que entendemos cada passo do
algoritmo (montagem das variáveis, regressão Ridge e resolução do sistema
linear por eliminação de Gauss).
"""

import math

from .parametros import HOLDOUT, JANELAS, LAGS, LAMBDAS, MIN_HIST, N_DOBRAS, PASSO_CV


def linha_features(y, ord0, t):
    """Monta o vetor de variáveis usado para prever y[t] a partir de y[:t]."""
    linha = [float(y[t - lag]) for lag in LAGS]
    for j in JANELAS:
        linha.append(sum(y[t - j:t]) / j)
    ordinal = ord0 + t
    dia_semana = (ordinal - 1) % 7  # 0 = segunda-feira
    linha.extend(1.0 if dia_semana == d else 0.0 for d in range(1, 7))
    angulo = 2 * math.pi * (ordinal % 365.25) / 365.25
    linha.append(math.sin(angulo))
    linha.append(math.cos(angulo))
    linha.append(t / 365.0)
    return linha


def resolver_sistema(A, b):
    """Resolve A x = b por eliminação de Gauss com pivoteamento parcial."""
    n = len(A)
    M = [list(A[i]) + [b[i]] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        p = M[col][col]
        for r in range(col + 1, n):
            f = M[r][col] / p
            if f:
                linha_r, linha_c = M[r], M[col]
                for k in range(col, n + 1):
                    linha_r[k] -= f * linha_c[k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = M[i][n] - sum(M[i][k] * x[k] for k in range(i + 1, n))
        x[i] = s / M[i][i]
    return x


def ajustar_ridge(X, y, lam):
    """Regressão Ridge com variáveis padronizadas: (ZᵀZ + λI) w = Zᵀ(y - ȳ)."""
    n, f = len(X), len(X[0])
    mu = [sum(X[i][j] for i in range(n)) / n for j in range(f)]
    sd = []
    for j in range(f):
        v = sum((X[i][j] - mu[j]) ** 2 for i in range(n)) / n
        s = math.sqrt(v)
        sd.append(s if s > 0 else 1.0)
    Z = [[(X[i][j] - mu[j]) / sd[j] for j in range(f)] for i in range(n)]
    ym = sum(y) / n
    yc = [v - ym for v in y]
    A = [[0.0] * f for _ in range(f)]
    b = [0.0] * f
    for i in range(n):
        zi = Z[i]
        for a in range(f):
            za = zi[a]
            if za == 0.0:
                continue
            linha = A[a]
            for c in range(f):
                linha[c] += za * zi[c]
            b[a] += za * yc[i]
    for a in range(f):
        A[a][a] += lam
    w = resolver_sistema(A, b)
    return mu, sd, w, ym


def prever_linha(modelo, x):
    mu, sd, w, ym = modelo
    return sum(((x[j] - mu[j]) / sd[j]) * w[j] for j in range(len(w))) + ym


def treinar(y, ord0, lam):
    X = [linha_features(y, ord0, t) for t in range(MIN_HIST, len(y))]
    return ajustar_ridge(X, [float(v) for v in y[MIN_HIST:]], lam)


def prever_recursivo(modelo, y, ord0, horizonte):
    buf = [float(v) for v in y]
    n = len(buf)
    for t in range(n, n + horizonte):
        p = prever_linha(modelo, linha_features(buf, ord0, t))
        buf.append(max(0.0, p))
    return buf[n:]


def mae(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def desvio(valores):
    m = sum(valores) / len(valores)
    return math.sqrt(sum((v - m) ** 2 for v in valores) / len(valores))


def processar_serie(y, ord0, horizonte):
    """Seleciona λ por validação cruzada, mede o erro no holdout e prevê o futuro."""
    y = [float(v) for v in y]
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
        erro = sum(erros) / len(erros)
        if melhor_erro is None or erro < melhor_erro - 1e-9:
            melhor_lam, melhor_erro = lam, erro

    m = treinar(treino, ord0, melhor_lam)
    p = prever_recursivo(m, treino, ord0, HOLDOUT)
    real = y[n - HOLDOUT:]
    base = [sum(treino[-28:]) / 28] * HOLDOUT
    residuos = [a - b for a, b in zip(p, real)]

    modelo_final = treinar(y, ord0, melhor_lam)
    previsao = prever_recursivo(modelo_final, y, ord0, horizonte)
    return {
        "lambda": melhor_lam,
        "erro_cv": melhor_erro,
        "mae_modelo": mae(p, real),
        "mae_baseline": mae(base, real),
        "sigma": desvio(residuos),
        "previsao": previsao,
        "pesos": modelo_final[2],
    }
