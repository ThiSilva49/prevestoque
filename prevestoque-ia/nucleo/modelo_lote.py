"""Motor em lote: todos os produtos de uma vez, em tensores 3D.

Em vez de treinar um produto por vez, empilhamos as séries de P produtos
numa matriz (P × n) e as variáveis num tensor (P × T × F). Os P sistemas
lineares do Ridge são resolvidos juntos (``linalg.solve`` em lote) e a
previsão recursiva avança um dia para todos os produtos ao mesmo tempo.

O código recebe o módulo de arrays ``xp`` como parâmetro: com ``numpy``
roda na CPU; com ``cupy`` exatamente o mesmo código roda na GPU (CUDA).
"""

from .parametros import HOLDOUT, LAMBDAS, MIN_HIST, N_DOBRAS, PASSO_CV


def matriz_features(xp, Y, ord0, ts):
    """Y: (P, n). Retorna o tensor (P, T, F) de variáveis para os índices ``ts``."""
    ts = xp.asarray(ts)
    P = Y.shape[0]
    T = ts.shape[0]
    acum = xp.concatenate([xp.zeros((P, 1)), xp.cumsum(Y, axis=1)], axis=1)
    ordinais = ord0 + ts
    dia_semana = (ordinais - 1) % 7
    angulo = 2 * xp.pi * (ordinais % 365.25) / 365.25
    comuns = xp.concatenate([
        (dia_semana[:, None] == xp.arange(1, 7)[None, :]).astype(float),
        xp.sin(angulo)[:, None], xp.cos(angulo)[:, None],
        (ts / 365.0)[:, None],
    ], axis=1)  # (T, 9) iguais para todos os produtos
    proprias = xp.stack([
        Y[:, ts - 1], Y[:, ts - 7], Y[:, ts - 14],
        (acum[:, ts] - acum[:, ts - 7]) / 7,
        (acum[:, ts] - acum[:, ts - 28]) / 28,
    ], axis=2)  # (P, T, 5)
    return xp.concatenate([proprias, xp.broadcast_to(comuns, (P, T, comuns.shape[1]))], axis=2)


def ajustar_ridge(xp, X, Yt, lams):
    """X: (P,T,F), Yt: (P,T), lams: (P,). Resolve os P sistemas de uma vez."""
    mu = X.mean(axis=1)
    sd = X.std(axis=1)
    sd = xp.where(sd == 0, 1.0, sd)
    Z = (X - mu[:, None, :]) / sd[:, None, :]
    ym = Yt.mean(axis=1)
    Zt = xp.transpose(Z, (0, 2, 1))
    F = X.shape[2]
    A = Zt @ Z + lams[:, None, None] * xp.eye(F)[None, :, :]
    b = Zt @ (Yt - ym[:, None])[:, :, None]
    w = xp.linalg.solve(A, b)[:, :, 0]
    return mu, sd, w, ym


def treinar(xp, Y, ord0, lams):
    ts = xp.arange(MIN_HIST, Y.shape[1])
    return ajustar_ridge(xp, matriz_features(xp, Y, ord0, ts), Y[:, MIN_HIST:], lams)


def prever_recursivo(xp, modelo, Y, ord0, horizonte):
    mu, sd, w, ym = modelo
    P, n = Y.shape
    buf = xp.empty((P, n + horizonte))
    buf[:, :n] = Y
    for t in range(n, n + horizonte):
        x = matriz_features(xp, buf[:, :t], ord0, [t])[:, 0, :]
        p = (((x - mu) / sd) * w).sum(axis=1) + ym
        buf[:, t] = xp.maximum(p, 0.0)
    return buf[:, n:]


def processar_lote(xp, Y, ord0, horizonte):
    """Retorna uma lista de resultados (um por linha de Y), no mesmo formato dos outros motores."""
    Y = xp.asarray(Y, dtype=float)
    P, n = Y.shape
    treino = Y[:, : n - HOLDOUT]

    erros_lam = []
    for lam in LAMBDAS:
        lams = xp.full(P, lam)
        soma = xp.zeros(P)
        for k in range(N_DOBRAS, 0, -1):
            corte = treino.shape[1] - k * PASSO_CV
            m = treinar(xp, treino[:, :corte], ord0, lams)
            p = prever_recursivo(xp, m, treino[:, :corte], ord0, PASSO_CV)
            soma = soma + xp.abs(p - treino[:, corte:corte + PASSO_CV]).mean(axis=1)
        erros_lam.append(soma / N_DOBRAS)
    erros_lam = xp.stack(erros_lam)  # (L, P)

    # mesma regra de desempate dos outros motores: só troca se melhorar mais que 1e-9
    melhor_idx = xp.zeros(P, dtype=int)
    melhor_erro = erros_lam[0].copy()
    for i in range(1, len(LAMBDAS)):
        melhora = erros_lam[i] < melhor_erro - 1e-9
        melhor_idx = xp.where(melhora, i, melhor_idx)
        melhor_erro = xp.where(melhora, erros_lam[i], melhor_erro)
    lams = xp.asarray(LAMBDAS)[melhor_idx]

    m = treinar(xp, treino, ord0, lams)
    p = prever_recursivo(xp, m, treino, ord0, HOLDOUT)
    real = Y[:, n - HOLDOUT:]
    base = treino[:, -28:].mean(axis=1)[:, None]

    mae_modelo = xp.abs(p - real).mean(axis=1)
    mae_base = xp.abs(base - real).mean(axis=1)
    sigma = (p - real).std(axis=1)

    final = treinar(xp, Y, ord0, lams)
    previsao = prever_recursivo(xp, final, Y, ord0, horizonte)

    def cpu(a):
        return a.get() if hasattr(a, "get") else a

    lams, melhor_erro, mae_modelo, mae_base, sigma, previsao, pesos = map(
        cpu, (lams, melhor_erro, mae_modelo, mae_base, sigma, previsao, final[2]))
    return [
        {
            "lambda": float(lams[i]),
            "erro_cv": float(melhor_erro[i]),
            "mae_modelo": float(mae_modelo[i]),
            "mae_baseline": float(mae_base[i]),
            "sigma": float(sigma[i]),
            "previsao": [float(v) for v in previsao[i]],
            "pesos": [float(v) for v in pesos[i]],
        }
        for i in range(P)
    ]
