# 01 - Visão geral e requisitos

## 1. Problema

O pequeno varejo (mercadinhos, mercearias, farmácias de bairro) decide as compras pela intuição. Isso gera dois prejuízos:

- **Ruptura**: o produto acaba antes de o fornecedor entregar, o cliente vai embora e a venda se perde.
- **Excesso**: compra-se mais do que se vende, o capital de giro fica parado e há perda por validade.

Os sistemas de estoque que essas lojas usam mostram **quanto há hoje**, mas não respondem à pergunta que importa: **quanto vou vender nos próximos dias e quanto preciso comprar agora?**

## 2. Solução proposta

Um sistema web que, além do controle de estoque tradicional, **aprende o padrão de vendas de cada produto** (dia da semana, sazonalidade anual, tendência, efeito dos últimos dias) e transforma essa previsão em **sugestão de compra** que leva em conta o prazo de entrega de cada fornecedor e a incerteza do próprio modelo.

## 3. Objetivos

| # | Objetivo | Como medir |
|---|---|---|
| O1 | Prever a demanda diária de cada produto para 30 dias | Erro médio absoluto (MAE) menor que o da média móvel de 28 dias |
| O2 | Sugerir quanto comprar de cada produto | Ponto de pedido e quantidade calculados para todos os produtos com previsão |
| O3 | Processar o treinamento de forma eficiente | Aceleração medida no benchmark frente à versão em Python puro |
| O4 | Oferecer um sistema completo e seguro | Autenticação, perfis, regras de negócio, auditoria e testes automatizados |

## 4. Atores (perfis)

| Perfil | Pode |
|---|---|
| **Operador** | Entrar no sistema, ver o painel e os produtos, registrar entradas e saídas, consultar movimentações |
| **Gerente** | Tudo do operador + ajustes de inventário, cadastro de produtos, fornecedores e categorias, previsões, sugestão de compra, benchmark e relatórios |
| **Administrador** | Tudo do gerente + gestão de usuários e trilha de auditoria |

## 5. Requisitos funcionais

| ID | Requisito | Perfil mínimo |
|---|---|---|
| RF01 | Autenticar o usuário por e-mail e senha e encerrar a sessão | todos |
| RF02 | Restringir telas e operações conforme o perfil do usuário | todos |
| RF03 | Exibir painel com faturamento de 30 dias, valor em estoque, produtos ativos, alertas e gráficos | Operador |
| RF04 | Listar produtos com busca por nome/SKU, filtro por categoria e situação, e paginação | Operador |
| RF05 | Cadastrar, editar, desativar e reativar produtos | Gerente |
| RF06 | Registrar entrada e saída de mercadoria | Operador |
| RF07 | Registrar ajuste de inventário com justificativa | Gerente |
| RF08 | Consultar o histórico de movimentações com filtros por produto, tipo e período | Operador |
| RF09 | Cadastrar fornecedores com prazo de entrega e categorias de produto | Gerente |
| RF10 | Treinar o modelo e gerar a previsão de demanda de 30 dias para todos os produtos ativos | Gerente |
| RF11 | Exibir, por produto, o erro do modelo comparado ao da média móvel | Gerente |
| RF12 | Calcular e exibir a sugestão de compra (status, ponto de pedido, quantidade e custo) | Gerente |
| RF13 | Exportar o pedido de compra em CSV | Gerente |
| RF14 | Executar benchmark dos motores de processamento e exibir tempos e aceleração | Gerente |
| RF15 | Gerar relatórios de receita, margem, ranking de produtos e curva ABC, com exportação em CSV | Gerente |
| RF16 | Cadastrar, editar e desativar usuários | Administrador |
| RF17 | Registrar e consultar a auditoria das ações (login, movimentações, cadastros, previsões) | Administrador |
| RF18 | Disponibilizar API REST em JSON para indicadores, produtos, previsões, sugestões e movimentações | conforme o recurso |

## 6. Requisitos não funcionais

| ID | Requisito |
|---|---|
| RNF01 | Senhas armazenadas apenas como hash (PBKDF2/scrypt, via Werkzeug) |
| RNF02 | Proteção contra CSRF em todos os formulários; API aceita apenas JSON |
| RNF03 | Consultas SQL sempre parametrizadas (proteção contra SQL injection) |
| RNF04 | Gerar previsões para 36 produtos com 2 anos de histórico em menos de 1 segundo |
| RNF05 | Todos os motores de processamento devem produzir o mesmo resultado (diferença < 10^-8) |
| RNF06 | Interface responsiva, em português, com rótulos acessíveis em formulários e gráficos |
| RNF07 | Núcleo computacional desacoplado da web (pode ser usado e testado sozinho) |
| RNF08 | Instalação com um único comando e dados de demonstração gerados automaticamente |
| RNF09 | Cobertura de testes automatizados das regras de negócio, do modelo e das telas |

## 7. Regras de negócio

| ID | Regra |
|---|---|
| RN01 | O estoque de um produto **nunca** pode ficar negativo; uma saída maior que o saldo é recusada |
| RN02 | Entradas e saídas exigem quantidade inteira maior que zero |
| RN03 | Ajustes podem ser positivos ou negativos, mas só gerente/admin podem fazê-los, sempre com justificativa |
| RN04 | Não se registram movimentações com data futura |
| RN05 | Produto inativo não recebe movimentações e não entra nas previsões |
| RN06 | O SKU é único; o preço de venda não pode ser menor que o de custo |
| RN07 | O saldo do produto só muda por movimentação (nunca é editado diretamente), e a atualização do saldo e o registro da movimentação ocorrem na mesma transação |
| RN08 | O prazo de entrega do fornecedor fica entre 1 e 30 dias (padrão de 7 dias quando não há fornecedor) |
| RN09 | Estoque de segurança = 1,65 * sigma * raiz(prazo) (nível de serviço de cerca de 95%), sendo sigma o desvio do erro do modelo no teste |
| RN10 | Ponto de pedido = demanda prevista durante o prazo + estoque de segurança; abaixo dele a compra é **urgente** |
| RN11 | Quantidade sugerida = demanda prevista em (prazo + 14 dias) + segurança - estoque atual (nunca abaixo do estoque mínimo) |
| RN12 | Uma categoria com produtos vinculados não pode ser excluída |
| RN13 | O administrador não pode desativar nem rebaixar o próprio usuário |
| RN14 | São necessários pelo menos 154 dias de histórico de vendas para treinar o modelo |
