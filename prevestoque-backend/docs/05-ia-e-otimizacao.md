# 05 · Inteligência Artificial e otimização de processamento

Este é o componente integrado com a disciplina de **Tópicos Avançados**. Não é um chatbot nem uma chamada a uma API externa: o modelo foi **implementado pela equipe**, roda dentro do sistema e o resultado dele **muda o que o sistema faz** (a sugestão de compra).

## 1. O modelo: regressão Ridge para séries temporais

Para cada produto existe uma série `y[0], y[1], …, y[n-1]` com as unidades vendidas por dia. Para prever `y[t]`, montamos um vetor com **14 variáveis**:

| Variáveis | Quantidade | O que capturam |
|---|---|---|
| `lag_1`, `lag_7`, `lag_14` | 3 | Vendas de ontem, de uma semana atrás e de duas semanas atrás |
| `media_7`, `media_28` | 2 | Nível recente e nível do mês |
| `ter` … `dom` (one-hot, segunda é a referência) | 6 | Efeito do dia da semana |
| `sazonal_sen`, `sazonal_cos` | 2 | Sazonalidade anual (posição no ano no círculo trigonométrico) |
| `tendencia` | 1 | Crescimento ou queda ao longo do tempo |

As variáveis são padronizadas (`z = (x − μ) / σ`) e os pesos saem da **fórmula fechada do Ridge**:

```
w = (ZᵀZ + λI)⁻¹ · Zᵀ (y − ȳ)          previsão = z · w + ȳ
```

O termo `λI` (regularização) impede pesos exagerados quando as variáveis são parecidas entre si (por exemplo, `lag_7` e `media_7`).

### Previsão recursiva

Para prever 30 dias, o modelo prevê o dia 1, coloca essa previsão na série, recalcula as variáveis e prevê o dia 2, e assim por diante. As previsões negativas viram zero.

## 2. Como sabemos que funciona (validação)

1. **Validação cruzada temporal** para escolher λ ∈ {0,1; 1; 10; 100}: em 3 janelas de 14 dias, treinamos com os dados anteriores à janela e medimos o erro dentro dela. Nunca se usa o futuro para prever o passado.
2. **Holdout de 28 dias**: os últimos 28 dias ficam escondidos. Treinamos com o resto, prevemos esses 28 dias e medimos o **MAE** (erro médio absoluto, em unidades por dia).
3. **Comparação com uma linha de base**: a média móvel de 28 dias, que é o "achismo educado" que o lojista faria.
4. O **desvio do erro** no holdout (σ) alimenta o estoque de segurança da sugestão de compra, então a incerteza do modelo vira proteção contra ruptura.

**Resultado nos dados de demonstração:** erro **22% menor** que a média móvel no total, e o modelo venceu em **30 de 36 produtos**. Os resultados atualizados ficam na tela *Previsão de demanda*.

## 3. Otimização: cinco motores, o mesmo resultado

| Motor | Técnica | Onde está |
|---|---|---|
| **Python puro** | Listas e laços; sistema linear por **eliminação de Gauss com pivoteamento** escrita à mão | `nucleo/modelo_python.py` |
| **NumPy vetorizado** | Matriz de variáveis montada de uma vez; médias móveis em O(n) com `cumsum`; álgebra em BLAS (SIMD) | `nucleo/modelo_numpy.py` |
| **Multiprocessamento** | Paralelismo de dados: os produtos são divididos entre os núcleos da CPU (`ProcessPoolExecutor`, que escapa do GIL) | `nucleo/motores.py` |
| **Em lote (CPU)** | Todos os produtos num tensor `P × T × F`; os P sistemas resolvidos com um único `linalg.solve` em lote; a previsão recursiva avança todos os produtos juntos | `nucleo/modelo_lote.py` |
| **GPU (CUDA)** | O **mesmo código** do motor em lote, com `xp = cupy`: os tensores vão para a placa de vídeo | `nucleo/modelo_lote.py` (ativado se houver GPU NVIDIA + CuPy) |

Os testes (`tests/test_nucleo.py`) garantem que **todos os motores escolhem o mesmo λ e produzem a mesma previsão** (diferença < 10⁻⁸). A otimização não muda a resposta, só o tempo.

## 4. Benchmarks medidos

Máquina de desenvolvimento: 16 núcleos lógicos, sem GPU NVIDIA. Cada produto tem 730 dias de histórico e cada execução faz 4 λ × 3 dobras + holdout + treino final (14 treinos e cerca de 400 passos de previsão por produto).

| Produtos | Python puro | NumPy | Multiprocessamento | Em lote | Melhor aceleração |
|---:|---:|---:|---:|---:|---|
| 10 | 1,72 s | 0,115 s | 0,508 s | **0,046 s** | 37,7× (lote vs. Python puro) |
| 50 | 9,46 s | 0,648 s | 0,903 s | **0,140 s** | **67,6×** (lote vs. Python puro) |
| 200 | ~38 s (estimado) | 2,75 s | 1,31 s | **0,82 s** | 3,3× (lote vs. NumPy) |
| 1000 | ~190 s (estimado) | 13,2 s | **3,55 s** | 4,21 s | 3,7× (paralelo vs. NumPy) · ~53× vs. Python puro |

### Leitura dos resultados

- **Vetorizar é o maior ganho** (≈ 15×): sair do laço em Python para operações de matriz em código nativo.
- **O multiprocessamento tem custo fixo** (~0,4 s para criar os processos no Windows). Com poucos produtos ele perde para o NumPy sequencial; a partir de ~100 produtos ele compensa e, com 1000, é o mais rápido.
- **O motor em lote vence em lojas pequenas e médias**, porque elimina o custo de chamar o NumPy produto por produto. Em escala muito grande, a previsão recursiva (30 passos sequenciais) vira o gargalo, e é aí que a **GPU** e a **combinação lote + processos** são os próximos passos.
- A escolha do motor é uma **decisão técnica medida**, não um palpite. O sistema usa o motor em lote por padrão porque um mercadinho tem dezenas ou centenas de produtos, não milhares.

Para reproduzir: `python benchmark.py --produtos 10 50 200 1000`.

## 5. Limitações honestas

- Os dados de demonstração são **simulados**. Com dados reais, o ganho pode ser maior ou menor.
- Produtos sem histórico (lançamentos) não têm previsão confiável; o sistema exige 154 dias de série.
- Ruptura de estoque "esconde" demanda: se o produto acabou, a venda registrada é zero, mesmo que houvesse procura. Uma melhoria futura é marcar esses dias e tratá-los como dados faltantes.
- O motor de GPU foi escrito e tem o código coberto pelo mesmo teste do motor em lote (via NumPy), mas não foi executado numa placa NVIDIA durante o desenvolvimento.
