"""Núcleo computacional do PrevEstoque.

Pacote independente do sistema web: contém o modelo de previsão de
demanda (regressão Ridge implementada do zero) em quatro motores de
execução, usados para demonstrar a otimização de processamento:

- ``python_puro``     : implementação de referência, só com listas e laços;
- ``numpy``           : versão vetorizada com NumPy (BLAS/SIMD);
- ``numpy_paralelo``  : versão NumPy distribuída em vários processos (CPU multinúcleo);
- ``numpy_lote``      : todos os produtos processados de uma vez em tensores 3D;
- ``gpu_lote``        : o mesmo código em lote rodando na GPU com CuPy (CUDA), quando disponível.
"""

from .motores import MODOS, modos_disponiveis, processar  # noqa: F401
