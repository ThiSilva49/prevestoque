# 06 - API REST

Todos os endpoints respondem em JSON e usam a **mesma sessão** do sistema web (é preciso estar logado). Sem login, a resposta é `401`.

| Método | Endpoint | Perfil | Descrição |
|---|---|---|---|
| GET | `/api/indicadores` | Operador | Produtos ativos, valor em estoque, alertas, faturamento de 30 dias e variação |
| GET | `/api/produtos?q=texto` | Operador | Produtos ativos (com `em_alerta`) |
| GET | `/api/produtos/<id>/previsao` | Operador | Última previsão de 30 dias do produto, com datas e métricas |
| GET | `/api/compras/sugestoes` | Gerente | Itens a comprar (quantidade, status, ponto de pedido, custo) |
| POST | `/api/movimentacoes` | Operador | Registra uma movimentação (as mesmas regras da tela) |

## Exemplo: registrar uma venda

```http
POST /api/movimentacoes
Content-Type: application/json

{ "produto_id": 1, "tipo": "saida", "quantidade": 3, "observacao": "venda balcão" }
```

Respostas:

| Código | Quando | Corpo |
|---|---|---|
| `201` | Sucesso | `{"id": 27610, "saldo": 236}` |
| `415` | Corpo não é JSON | `{"erro": "envie JSON (Content-Type: application/json)"}` |
| `422` | Regra de negócio violada | `{"erro": "Estoque insuficiente: saldo atual 2, operação -3."}` |
| `401` | Sem login | `{"erro": "autenticação necessária"}` |

## Exemplo: previsão de um produto

```json
GET /api/produtos/1/previsao
{
  "produto_id": 1,
  "gerado_em": "2026-12-04 11:07:41",
  "datas": ["2026-12-04", "2026-12-05", "..."],
  "previsao": [41.4, 44.3, "..."],
  "mae_modelo": 7.31,
  "mae_baseline": 10.35,
  "modo": "numpy_lote"
}
```
