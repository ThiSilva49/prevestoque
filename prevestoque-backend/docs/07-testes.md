# 07 · Testes

Executar: `python -m pytest` (35 testes, cerca de 11 segundos). Cada teste usa um **banco temporário** com 6 produtos e 220 dias de vendas, então nenhum teste altera o banco de demonstração.

## O que é testado

### Núcleo computacional · `tests/test_nucleo.py`

| Teste | Verifica |
|---|---|
| `test_features_python_e_numpy_iguais` | A matriz de variáveis vetorizada é idêntica à montada linha a linha |
| `test_ridge_recupera_coeficientes_conhecidos` | Com dados gerados por uma fórmula conhecida, o Ridge recupera os coeficientes |
| `test_eliminacao_de_gauss` | O solver escrito à mão dá o mesmo resultado que o `numpy.linalg.solve` |
| `test_motores_dao_o_mesmo_resultado_que_python_puro` (×3) | NumPy, multiprocessamento e lote escolhem o mesmo λ e geram a mesma previsão que o Python puro |
| `test_modelo_supera_media_movel_com_padrao_semanal` | Numa série com padrão semanal, o modelo erra menos que a média móvel; a previsão tem 30 dias e nunca é negativa |
| `test_modo_invalido` | Um motor desconhecido gera erro |

### Regras de negócio · `tests/test_regras.py`

| Teste | Regra |
|---|---|
| `test_entrada_e_saida_atualizam_saldo` | O saldo é atualizado corretamente |
| `test_saida_maior_que_saldo_e_recusada` | RN01: estoque nunca negativo |
| `test_quantidade_invalida` (×3) | RN02: zero, negativo e texto são recusados |
| `test_operador_nao_pode_ajustar` | RN03: ajuste só para gerente/admin |
| `test_ajuste_exige_justificativa` | RN03: justificativa obrigatória |
| `test_ajuste_do_gerente` | O ajuste negativo do gerente funciona |
| `test_data_futura_recusada` | RN04 |
| `test_produto_inativo_nao_movimenta` | RN05 |
| `test_movimentacao_gera_log` | Auditoria |
| `test_dias_de_cobertura` | Em quantos dias o estoque acaba |
| `test_sugestao_urgente_quando_abaixo_do_ponto_de_pedido` | RN09–RN11, com o cálculo conferido à mão |
| `test_sugestao_ok_com_estoque_alto` | Sem compra quando há estoque de sobra |

### Sistema web e API · `tests/test_web.py`

| Teste | Verifica |
|---|---|
| `test_sem_login_redireciona` / `test_api_sem_login_retorna_401` | Rotas protegidas |
| `test_login_invalido` / `test_usuario_desativado_nao_entra` | Autenticação |
| `test_paginas_por_perfil` (×3) | **Matriz de permissões**: cada perfil recebe 200 nas suas telas e 403 nas demais (16 URLs) |
| `test_csrf_bloqueia_formulario_sem_token` | Proteção CSRF |
| `test_fluxo_completo_previsao_e_compra` | Integração ponta a ponta: gerar previsões → API de previsão → sugestão de compra → CSV |
| `test_benchmark_pela_interface` | O benchmark roda pela tela e confirma resultados idênticos |
| `test_api_movimentacao` | API: 201, 422 (regra), 415 (não-JSON), 403 (perfil) |
| `test_criar_produto_e_validacoes` | Cadastro, SKU duplicado e preço de venda menor que o de custo |
| `test_admin_nao_pode_se_desativar` | RN13 |

## Testes manuais (roteiro para a banca)

1. Entrar como **operador** e conferir que o menu não mostra *Inteligência* nem *Administração*. Acessar `/ia/previsoes` direto pela URL deve dar **403**.
2. Registrar uma **saída** maior que o saldo e ver a mensagem *Estoque insuficiente*.
3. Entrar como **gerente**, gerar previsões e abrir um produto para ver o gráfico com a linha prevista.
4. Abrir *Sugestão de compra* e exportar o CSV.
5. Abrir *Desempenho* e medir os 4 motores com 12 produtos.
6. Entrar como **admin** e conferir na *Auditoria* todas as ações feitas acima.
