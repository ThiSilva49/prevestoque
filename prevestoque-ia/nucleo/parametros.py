"""Parâmetros do modelo de previsão de demanda.

Todos os motores (Python puro, NumPy, paralelo e em lote/GPU) usam
exatamente os mesmos parâmetros, para que os resultados sejam idênticos
e a comparação de desempenho seja justa.
"""

# Defasagens (lags) usadas como variáveis explicativas: vendas de ontem,
# de 7 dias atrás e de 14 dias atrás.
LAGS = (1, 7, 14)

# Janelas das médias móveis (em dias).
JANELAS = (7, 28)

# Quantidade mínima de histórico antes do primeiro ponto de treino.
MIN_HIST = 28

# Valores de regularização testados na validação cruzada (Ridge).
LAMBDAS = (0.1, 1.0, 10.0, 100.0)

# Validação cruzada temporal: número de dobras e tamanho de cada janela.
N_DOBRAS = 3
PASSO_CV = 14

# Últimos dias separados para medir o erro do modelo (holdout).
HOLDOUT = 28

# Horizonte padrão de previsão (dias).
HORIZONTE_PADRAO = 30

# Tamanho mínimo de uma série para que o modelo possa ser treinado.
TAMANHO_MINIMO = MIN_HIST + HOLDOUT + N_DOBRAS * PASSO_CV + 56

# Número de variáveis: 3 lags + 2 médias + 6 dias da semana + sen/cos anual + tendência
N_FEATURES = len(LAGS) + len(JANELAS) + 6 + 2 + 1

NOMES_FEATURES = (
    [f"lag_{l}" for l in LAGS]
    + [f"media_{j}" for j in JANELAS]
    + ["ter", "qua", "qui", "sex", "sab", "dom"]
    + ["sazonal_sen", "sazonal_cos", "tendencia"]
)
