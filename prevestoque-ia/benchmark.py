"""Benchmark de linha de comando do núcleo computacional.

Gera séries sintéticas (sem precisar do banco) e mede o tempo de cada motor
para várias quantidades de produtos. Ótimo para mostrar no vídeo.

Uso:
    python benchmark.py                    # 10, 50 e 200 produtos
    python benchmark.py --produtos 20 100  # tamanhos escolhidos
    python benchmark.py --sem-python       # pula o Python puro (o mais lento)
"""

import argparse
from datetime import date

import numpy as np

from nucleo import modos_disponiveis, processar


def gerar_series(n_produtos, dias=730, semente=7):
    rng = np.random.default_rng(semente)
    ord0 = date(2024, 12, 4).toordinal()
    t = np.arange(dias)
    dia_semana = (ord0 + t - 1) % 7
    series = {}
    for i in range(n_produtos):
        media = rng.uniform(4, 60)
        lam = media * (1 + 0.35 * (dia_semana >= 4)) * (1 + 0.2 * np.sin(2 * np.pi * (t + rng.integers(365)) / 365))
        series[i] = rng.poisson(lam).astype(float).tolist()
    return series, ord0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--produtos", type=int, nargs="+", default=[10, 50, 200])
    ap.add_argument("--sem-python", action="store_true")
    args = ap.parse_args()

    modos = list(modos_disponiveis())
    if args.sem_python:
        modos.remove("python_puro")

    print(f"Motores: {', '.join(modos)}\n")
    for n in args.produtos:
        series, ord0 = gerar_series(n)
        print(f"== {n} produtos × 730 dias ==")
        tempos, ref = {}, None
        for modo in modos:
            if modo == "python_puro" and n > 50:
                print(f"  {modo:<16} (pulado: lento demais para {n} produtos)")
                continue
            res, seg = processar(series, ord0, 30, modo)
            tempos[modo] = seg
            if ref is None:
                ref = res
            dif = max(abs(a - b) for k in series for a, b in zip(res[k]["previsao"], ref[k]["previsao"]))
            print(f"  {modo:<16} {seg:8.3f} s   (diferença máx. vs. referência: {dif:.1e})")
        base = tempos.get("python_puro") or tempos.get("numpy")
        nome_base = "python_puro" if "python_puro" in tempos else "numpy"
        print("  Aceleração vs. " + nome_base + ": " +
              ", ".join(f"{m} {base / s:.1f}×" for m, s in tempos.items()) + "\n")


if __name__ == "__main__":
    main()
