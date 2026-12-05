# 02 - Casos de uso

## Diagrama

```mermaid
flowchart LR
    OP([Operador])
    GE([Gerente])
    AD([Administrador])

    subgraph Sistema PrevEstoque
        UC01[UC01 Entrar / sair]
        UC02[UC02 Consultar painel]
        UC03[UC03 Consultar produtos]
        UC04[UC04 Registrar entrada/saída]
        UC05[UC05 Consultar movimentações]
        UC06[UC06 Ajustar inventário]
        UC07[UC07 Manter produtos]
        UC08[UC08 Manter fornecedores e categorias]
        UC09[UC09 Gerar previsões de demanda]
        UC10[UC10 Consultar sugestão de compra]
        UC11[UC11 Executar benchmark]
        UC12[UC12 Emitir relatórios]
        UC13[UC13 Manter usuários]
        UC14[UC14 Consultar auditoria]
    end

    OP --- UC01 & UC02 & UC03 & UC04 & UC05
    GE --- UC06 & UC07 & UC08 & UC09 & UC10 & UC11 & UC12
    AD --- UC13 & UC14
    GE -. herda .-> OP
    AD -. herda .-> GE
```

## Descrição dos principais casos de uso

### UC04 - Registrar entrada ou saída

| | |
|---|---|
| **Ator** | Operador (ou superior) |
| **Pré-condição** | Usuário autenticado; produto ativo |
| **Fluxo principal** | 1. O usuário abre *Nova movimentação*. 2. Escolhe o produto, o tipo, a quantidade e a data. 3. O sistema valida as regras RN01 a RN05. 4. Na mesma transação, o sistema grava a movimentação e atualiza o saldo. 5. Registra a auditoria. 6. Mostra o novo saldo. |
| **Fluxo alternativo** | 3a. Saída maior que o saldo: a operação é recusada com a mensagem "Estoque insuficiente". 3b. Data futura, quantidade inválida ou produto inativo: a operação é recusada com a mensagem correspondente. |
| **Pós-condição** | Saldo atualizado e movimentação registrada no histórico e na auditoria |

### UC06 - Ajustar inventário

| | |
|---|---|
| **Ator** | Gerente ou Administrador |
| **Fluxo principal** | Igual ao UC04 com tipo *ajuste*: a quantidade pode ser positiva ou negativa e a justificativa é obrigatória (RN03). |
| **Exceção** | Operador tentando ajustar: a operação é recusada (a opção nem aparece na tela dele). |

### UC09 - Gerar previsões de demanda

| | |
|---|---|
| **Ator** | Gerente |
| **Pré-condição** | Pelo menos 154 dias de histórico de vendas (RN14) |
| **Fluxo principal** | 1. O gerente abre *Previsão de demanda* e escolhe o motor de processamento. 2. O sistema monta as séries diárias de vendas de todos os produtos ativos. 3. Para cada produto, o núcleo escolhe o lambda por validação cruzada, mede o erro no holdout de 28 dias, treina com todo o histórico e prevê 30 dias. 4. As previsões são gravadas com as métricas. 5. O sistema mostra o ganho em relação à média móvel. |
| **Fluxo alternativo** | 2a. Histórico insuficiente: o sistema avisa e não gera nada. |

### UC10 - Consultar sugestão de compra

| | |
|---|---|
| **Ator** | Gerente |
| **Pré-condição** | Previsões geradas (UC09) |
| **Fluxo principal** | 1. O sistema combina a última previsão, o estoque atual, o prazo do fornecedor e o erro do modelo (RN09 a RN11). 2. Classifica cada produto como *urgente*, *planejar* ou *ok*. 3. Mostra a quantidade, o custo e em quantos dias o estoque acaba. 4. O gerente pode exportar o pedido em CSV. |

### UC11 - Executar benchmark

| | |
|---|---|
| **Ator** | Gerente |
| **Fluxo principal** | 1. O gerente escolhe os motores e a quantidade de produtos. 2. O sistema roda o mesmo treinamento em cada motor e mede o tempo. 3. Confere se todos chegaram ao mesmo resultado. 4. Grava e exibe os tempos, a aceleração e o gráfico. |

### UC13 - Manter usuários

| | |
|---|---|
| **Ator** | Administrador |
| **Fluxo principal** | Cadastrar ou editar o nome, o e-mail, o perfil, a senha e a situação (ativo/inativo). |
| **Regras** | E-mail único e válido; senha com no mínimo 6 caracteres; o administrador não pode desativar nem rebaixar a si mesmo (RN13). |
