"""Sugestão de compra baseada na previsão de demanda.

Para cada produto:
- prazo (L)            = prazo de entrega do fornecedor, em dias;
- cobertura (C)        = dias que a compra deve cobrir depois de chegar (padrão 14);
- estoque de segurança = z · σ · √L, com z = 1,65 (≈ 95% de nível de serviço) e
  σ = desvio do erro diário do modelo medido no holdout;
- ponto de pedido      = demanda prevista em L dias + estoque de segurança;
- quantidade sugerida  = demanda prevista em (L + C) dias + segurança − estoque atual.
"""

import math

from .previsao import ultimas_previsoes

Z_SERVICO = 1.65
COBERTURA_PADRAO = 14


def dias_de_cobertura(estoque, previsao):
    """Em quantos dias o estoque atual acaba, segundo a previsão."""
    acumulado = 0.0
    for i, v in enumerate(previsao):
        acumulado += v
        if acumulado > estoque:
            return i
    return None  # dura mais que o horizonte


def calcular_sugestao(estoque, previsao, prazo, sigma, estoque_minimo=0, cobertura=COBERTURA_PADRAO):
    prazo = max(1, min(int(prazo), len(previsao)))
    janela = min(prazo + cobertura, len(previsao))
    seguranca = Z_SERVICO * sigma * math.sqrt(prazo)
    ponto_pedido = sum(previsao[:prazo]) + seguranca
    necessario = max(sum(previsao[:janela]) + seguranca, estoque_minimo)
    quantidade = max(0, math.ceil(necessario - estoque))
    if estoque <= ponto_pedido or estoque <= estoque_minimo:
        status = "urgente"
    elif quantidade > 0:
        status = "planejar"
    else:
        status = "ok"
    return {
        "seguranca": seguranca,
        "ponto_pedido": ponto_pedido,
        "quantidade": quantidade,
        "status": status,
        "cobertura_dias": dias_de_cobertura(estoque, previsao),
    }


def sugestoes_de_compra(db, cobertura=COBERTURA_PADRAO):
    itens = []
    for p in ultimas_previsoes(db):
        s = calcular_sugestao(p["estoque_atual"], p["previsao"], p["prazo"], p["sigma"],
                              p["estoque_minimo"], cobertura)
        s.update(p)
        s["custo"] = s["quantidade"] * p["preco_custo"]
        itens.append(s)
    ordem = {"urgente": 0, "planejar": 1, "ok": 2}
    itens.sort(key=lambda i: (ordem[i["status"]], -(i["custo"])))
    return itens
