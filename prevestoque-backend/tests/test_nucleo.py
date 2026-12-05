"""Testes do núcleo computacional: corretude do modelo e equivalência entre os motores."""

from datetime import date

import numpy as np
import pytest

from nucleo import modelo_numpy, modelo_python, processar
from nucleo.parametros import N_FEATURES


def series_sinteticas(n=4, dias=300, semente=3):
    rng = np.random.default_rng(semente)
    ord0 = date(2025, 1, 6).toordinal()
    t = np.arange(dias)
    dow = (ord0 + t - 1) % 7
    return {i: rng.poisson((8 + 5 * i) * (1 + 0.5 * (dow >= 4))).astype(float).tolist() for i in range(n)}, ord0


def test_features_python_e_numpy_iguais():
    y = list(np.arange(60, dtype=float) % 9)
    ord0 = date(2025, 3, 1).toordinal()
    X = modelo_numpy.matriz_features(y, ord0, np.arange(28, 60))
    assert X.shape == (32, N_FEATURES)
    for i, t in enumerate(range(28, 60)):
        assert np.allclose(X[i], modelo_python.linha_features(y, ord0, t))


def test_ridge_recupera_coeficientes_conhecidos():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(500, 3))
    y = 2 * X[:, 0] - 3 * X[:, 1] + 0.5 * X[:, 2] + 10
    mu, sd, w, ym = modelo_numpy.ajustar_ridge(X, y, lam=1e-8)
    assert np.allclose(w / sd, [2, -3, 0.5], atol=1e-6)
    assert ym == pytest.approx(y.mean())


def test_eliminacao_de_gauss():
    A = [[4.0, -2.0, 1.0], [-2.0, 4.0, -2.0], [1.0, -2.0, 4.0]]
    b = [11.0, -16.0, 17.0]
    assert np.allclose(modelo_python.resolver_sistema(A, b), np.linalg.solve(A, b))


@pytest.mark.parametrize("modo", ["numpy", "numpy_paralelo", "numpy_lote"])
def test_motores_dao_o_mesmo_resultado_que_python_puro(modo):
    series, ord0 = series_sinteticas()
    ref, _ = processar(series, ord0, 14, "python_puro")
    res, _ = processar(series, ord0, 14, modo)
    for k in series:
        assert res[k]["lambda"] == ref[k]["lambda"]
        assert np.allclose(res[k]["previsao"], ref[k]["previsao"], atol=1e-8)
        assert res[k]["mae_modelo"] == pytest.approx(ref[k]["mae_modelo"], abs=1e-8)


def test_modelo_supera_media_movel_com_padrao_semanal():
    series, ord0 = series_sinteticas(n=3, dias=400)
    res, _ = processar(series, ord0, 30, "numpy_lote")
    for r in res.values():
        assert r["mae_modelo"] < r["mae_baseline"]
        assert len(r["previsao"]) == 30
        assert min(r["previsao"]) >= 0


def test_modo_invalido():
    with pytest.raises(ValueError):
        processar({1: [1.0] * 200}, 1, 5, "quantico")
