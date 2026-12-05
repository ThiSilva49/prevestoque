# Manual do Usuário

Este manual explica como usar o PrevEstoque no dia a dia. Para instalar e iniciar o sistema, veja o [README](README.md), o [Manual Técnico](MANUAL-TECNICO.md) ou dê dois cliques no arquivo `iniciar.bat`, na raiz do projeto.

## 1. Entrar no sistema

1. Abra o navegador em `http://127.0.0.1:5000`.
2. Informe o e-mail e a senha e clique em **Entrar**.
3. Para sair, clique em **Sair**, no canto superior direito.

Usuários de demonstração:

| Perfil | E-mail | Senha |
|---|---|---|
| Administrador | admin@prevestoque.com | admin123 |
| Gerente | gerente@prevestoque.com | gerente123 |
| Operador | operador@prevestoque.com | operador123 |

## 2. Perfis de acesso

O menu lateral mostra apenas as telas que o seu perfil pode usar.

| Perfil | O que pode fazer |
|---|---|
| Operador | Ver o painel e os produtos, registrar entradas e saídas e consultar as movimentações |
| Gerente | Tudo do operador, mais ajustes de inventário, cadastros, previsão de demanda, sugestão de compra, desempenho e relatórios |
| Administrador | Tudo do gerente, mais o cadastro de usuários e a auditoria |

## 3. Operação

### Painel

É a tela inicial. Mostra:

- o faturamento dos últimos 30 dias e a comparação com os 30 dias anteriores;
- o valor total do estoque (pelo preço de custo);
- a quantidade de produtos ativos;
- os produtos abaixo do estoque mínimo, com link para a lista;
- o gráfico de unidades vendidas por dia nos últimos 90 dias;
- o faturamento por categoria;
- as últimas movimentações.

### Produtos

- Use a busca no topo da tela para procurar por nome ou SKU.
- Filtre por **categoria** e por **situação** (ativos, abaixo do mínimo, inativos ou todos).
- Clique no nome de um produto para ver o detalhe: estoque atual, estoque mínimo, preços, em quantos dias o estoque acaba, o gráfico de vendas com a previsão e a sugestão de compra daquele produto.

Gerentes e administradores também podem:

- **Cadastrar** um produto pelo botão **Novo produto**, informando SKU, nome, categoria, fornecedor, preço de custo, preço de venda e estoque mínimo;
- **Editar** um produto pelo botão **Editar**, no detalhe do produto;
- **Desativar** ou **reativar** um produto. Produto inativo não recebe movimentações e não entra nas previsões.

Regras: o SKU não pode se repetir e o preço de venda não pode ser menor que o de custo.

### Nova movimentação

Use esta tela para registrar tudo o que entra ou sai do estoque.

1. Escolha o **produto**.
2. Escolha o **tipo**:
   - **Entrada**: chegada de mercadoria do fornecedor;
   - **Saída (venda)**: venda ao cliente;
   - **Ajuste de inventário**: correção após uma contagem (somente gerente ou administrador).
3. Informe a **quantidade** e a **data**.
4. No ajuste, preencha a **observação** com a justificativa (obrigatória).
5. Clique em **Registrar**. O sistema mostra o novo saldo do produto.

O sistema recusa a operação quando:

- a saída é maior que o estoque atual (o estoque nunca fica negativo);
- a quantidade é zero, negativa ou não é um número inteiro;
- a data está no futuro;
- o produto está inativo.

### Movimentações

Mostra o histórico de entradas, saídas e ajustes. Dá para filtrar por produto, por tipo e por período (datas inicial e final).

## 4. Inteligência (gerente e administrador)

### Previsão de demanda

1. Escolha o **motor de processamento**. O padrão, "NumPy em lote", é o mais rápido para uma loja pequena.
2. Clique em **Treinar e prever todos os produtos**.
3. O sistema treina o modelo com o histórico de vendas e mostra, para cada produto:
   - a demanda prevista para os próximos 30 dias;
   - o erro do modelo e o erro da média móvel;
   - o ganho do modelo em relação à média móvel.

No topo aparece o resumo do último treinamento: quanto o erro foi menor que o da média móvel e em quantos produtos o modelo foi melhor.

Clique no nome de um produto para ver o gráfico com a venda real (linha verde) e a previsão (linha laranja tracejada).

Observação: o produto precisa de pelo menos 154 dias de histórico de vendas para ter previsão.

### Sugestão de compra

Mostra o que comprar com base na última previsão:

- **Urgente** (vermelho): o estoque está abaixo do ponto de pedido. É preciso comprar agora;
- **Planejar** (laranja): ainda há estoque, mas é bom programar a compra;
- **OK**: não precisa comprar.

Para cada produto aparecem o fornecedor e o prazo de entrega, o estoque atual, em quantos dias ele acaba, o ponto de pedido, a quantidade sugerida e o custo.

Clique em **Exportar pedido (CSV)** para baixar a lista e enviar ao fornecedor ou abrir no Excel.

### Desempenho

Compara o tempo dos motores de processamento:

1. Marque os motores que quer comparar.
2. Informe a quantidade de produtos (até 36).
3. Clique em **Medir**.

O sistema mostra o tempo de cada motor, quantas vezes ele foi mais rápido que o Python puro e o histórico das medições. Evite usar o Python puro com muitos produtos, porque ele é o mais lento.

### Relatórios

1. Escolha o período (datas inicial e final).
2. Veja a receita e a margem por mês, os produtos que mais faturaram e a **curva ABC**:
   - **A**: produtos que somam 80% da receita;
   - **B**: os próximos 15%;
   - **C**: o restante.
3. Clique em **CSV** para exportar.

## 5. Cadastros (gerente e administrador)

### Fornecedores

Cadastre nome, CNPJ, telefone, e-mail e **prazo de entrega em dias** (de 1 a 30). O prazo é usado no cálculo da sugestão de compra. Quando o produto não tem fornecedor, o sistema considera 7 dias.

### Categorias

Crie categorias para agrupar os produtos. Uma categoria só pode ser excluída se não tiver produtos.

## 6. Administração (somente administrador)

### Usuários

Cadastre ou edite nome, e-mail, perfil, senha (mínimo de 6 caracteres) e situação (ativo ou inativo). O administrador não pode desativar nem rebaixar o próprio usuário.

### Auditoria

Lista tudo o que foi feito no sistema e por quem: logins (inclusive tentativas que falharam), movimentações, cadastros e previsões.

## 7. Mensagens comuns

| Mensagem | O que fazer |
|---|---|
| Estoque insuficiente | A saída é maior que o saldo. Confira a quantidade ou registre uma entrada antes. |
| Informe a justificativa do ajuste | Preencha a observação ao fazer um ajuste de inventário. |
| Não é permitido registrar movimentações no futuro | Corrija a data. |
| Seu perfil não tem permissão para acessar esta página | A tela é de um perfil acima do seu. Fale com o administrador. |
| Token CSRF inválido | A página ficou aberta por muito tempo. Recarregue e tente de novo. |
