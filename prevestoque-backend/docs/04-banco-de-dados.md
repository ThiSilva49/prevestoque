# 04 - Banco de dados

O script completo está em [`prevestoque/schema.sql`](../prevestoque/schema.sql). O banco é SQLite com chaves estrangeiras ativas (`PRAGMA foreign_keys = ON`).

## Diagrama entidade-relacionamento

```mermaid
erDiagram
    USUARIOS ||--o{ MOVIMENTACOES : registra
    USUARIOS ||--o{ LOGS : gera
    USUARIOS ||--o{ BENCHMARKS : executa
    CATEGORIAS ||--o{ PRODUTOS : classifica
    FORNECEDORES ||--o{ PRODUTOS : fornece
    PRODUTOS ||--o{ MOVIMENTACOES : tem
    PRODUTOS ||--o{ PREVISOES : recebe

    USUARIOS {
        int id PK
        text nome
        text email UK
        text senha_hash
        text perfil "admin | gerente | operador"
        int ativo
    }
    CATEGORIAS {
        int id PK
        text nome UK
    }
    FORNECEDORES {
        int id PK
        text nome
        text cnpj
        int prazo_entrega_dias "1 a 30"
    }
    PRODUTOS {
        int id PK
        text sku UK
        text nome
        int categoria_id FK
        int fornecedor_id FK
        real preco_custo
        real preco_venda
        int estoque_atual ">= 0"
        int estoque_minimo
        int ativo
    }
    MOVIMENTACOES {
        int id PK
        int produto_id FK
        text tipo "entrada | saida | ajuste"
        int quantidade
        text data
        int usuario_id FK
        text observacao
    }
    PREVISOES {
        int id PK
        int produto_id FK
        text data_base
        int horizonte_dias
        text previsao_json
        real demanda_total
        real mae_modelo
        real mae_baseline
        real sigma
        real lambda_ridge
        text modo
    }
    BENCHMARKS {
        int id PK
        text lote
        text modo
        int n_produtos
        real segundos
        real speedup
    }
    LOGS {
        int id PK
        int usuario_id FK
        text acao
        text detalhe
        text data
    }
```

## Dicionário de dados (resumo)

| Tabela | Finalidade | Restrições importantes |
|---|---|---|
| `usuarios` | Contas de acesso | `email` único; `perfil` em (admin, gerente, operador) |
| `categorias` | Agrupamento de produtos | `nome` único; não é excluída se tiver produtos |
| `fornecedores` | Origem da mercadoria | `prazo_entrega_dias` entre 1 e 30 (usado na sugestão de compra) |
| `produtos` | Itens vendidos | `sku` único; `estoque_atual >= 0` também garantido pelo banco; preços >= 0 |
| `movimentacoes` | Histórico de entradas, saídas e ajustes | `tipo` em (entrada, saida, ajuste); índices por (produto, data) e (tipo, data) |
| `previsoes` | Resultado de cada treinamento | Guarda a série prevista em JSON e as métricas (MAE do modelo, MAE da média móvel, sigma e lambda) |
| `benchmarks` | Medições de desempenho | Agrupadas por `lote` (uma execução com vários motores) |
| `logs` | Auditoria | Toda ação relevante do sistema |

## Consultas que alimentam a IA

Série diária de vendas por produto (dias sem venda são completados com zero na aplicação):

```sql
SELECT produto_id, data, SUM(quantidade) AS q
FROM movimentacoes
WHERE tipo = 'saida'
GROUP BY produto_id, data;
```

Última previsão de cada produto ativo (usada na sugestão de compra):

```sql
SELECT pv.*, p.estoque_atual, COALESCE(f.prazo_entrega_dias, 7) AS prazo
FROM previsoes pv
JOIN produtos p ON p.id = pv.produto_id
LEFT JOIN fornecedores f ON f.id = p.fornecedor_id
WHERE p.ativo = 1
  AND pv.id = (SELECT MAX(id) FROM previsoes WHERE produto_id = p.id);
```

## Dados de demonstração

`prevestoque/seed.py` cria 3 usuários, 5 fornecedores, 6 categorias e **36 produtos** de um mercadinho, com **2 anos de vendas simuladas** (cerca de 27 mil movimentações). A simulação inclui:

- mais vendas de sexta a domingo;
- sazonalidade anual (bebidas vendem mais no verão);
- tendência de crescimento ou queda por produto;
- promoções esporádicas, São João e fim de ano;
- ruído de Poisson;
- reposição automática quando o estoque chega ao ponto de pedido, respeitando o prazo do fornecedor;
- 5 produtos com fornecedor "atrasado" nas últimas semanas, para gerar alertas reais.
