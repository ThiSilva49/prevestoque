# 03 · Arquitetura

## Visão em camadas

```mermaid
flowchart TB
    subgraph Navegador
        UI[Telas HTML · Bootstrap · Chart.js]
    end
    subgraph Web["prevestoque/ (Flask)"]
        R[rotas/ · blueprints<br>painel, produtos, movimentações,<br>cadastros, ia, relatórios, admin, api]
        A[auth.py · sessão, perfis, CSRF]
        S[servicos/ · regras de negócio<br>estoque, previsão, compras, auditoria]
    end
    subgraph Nucleo["nucleo/ (núcleo computacional)"]
        M[motores.py · despacho e multiprocessamento]
        P1[modelo_python.py]
        P2[modelo_numpy.py]
        P3[modelo_lote.py · NumPy ou CuPy]
    end
    DB[(SQLite<br>schema.sql)]
    GPU[[GPU NVIDIA · CUDA<br>opcional]]

    UI -- HTTP/JSON --> R
    R --> A
    R --> S
    S --> DB
    S -- séries de vendas --> M
    M --> P1 & P2 & P3
    P3 -. CuPy .-> GPU
```

## Princípios

1. **Núcleo desacoplado.** O pacote `nucleo/` não importa nada do Flask nem do banco. Ele recebe listas de números e devolve números. Por isso ele pode ser testado sozinho, chamado pelo `benchmark.py` e usado em processos paralelos sem carregar a aplicação web.
2. **Regras de negócio fora das rotas.** As rotas só recebem a requisição e montam a tela. As regras ficam em `servicos/`, usadas tanto pelas telas quanto pela API, então a regra é a mesma nos dois caminhos.
3. **Mesma matemática, motores diferentes.** Os quatro motores implementam o mesmo algoritmo com os mesmos parâmetros (`nucleo/parametros.py`). Os testes garantem que os resultados são iguais, e isso torna a comparação de desempenho justa.
4. **Saldo consistente.** O saldo só é alterado dentro de `registrar_movimentacao`, numa transação junto com o registro da movimentação.

## Fluxo: gerar previsões

```mermaid
sequenceDiagram
    actor G as Gerente
    participant R as rotas/ia.py
    participant S as servicos/previsao.py
    participant DB as SQLite
    participant N as nucleo/motores.py

    G->>R: POST /ia/previsoes (modo=numpy_lote)
    R->>S: gerar_previsoes(db, usuario, modo)
    S->>DB: vendas diárias por produto (GROUP BY)
    DB-->>S: linhas
    S->>S: monta séries alinhadas (dias sem venda = 0)
    S->>N: processar(series, ord0, 30, modo)
    N->>N: validação cruzada → holdout → treino final → previsão recursiva
    N-->>S: {produto: previsão, erro, σ, λ} + tempo
    S->>DB: INSERT previsoes (transação) + log
    S-->>R: n produtos, segundos
    R-->>G: redireciona com mensagem de sucesso
```

## Fluxo: registrar movimentação

```mermaid
sequenceDiagram
    actor O as Operador
    participant R as rotas/movimentacoes.py
    participant E as servicos/estoque.py
    participant DB as SQLite

    O->>R: POST /movimentacoes/nova
    R->>R: valida token CSRF e sessão
    R->>E: registrar_movimentacao(...)
    E->>E: valida RN01–RN05
    alt regra violada
        E-->>R: RegraNegocioError
        R-->>O: mensagem de erro
    else ok
        E->>DB: BEGIN · UPDATE produtos · INSERT movimentacoes · COMMIT
        E->>DB: INSERT logs
        E-->>R: novo saldo
        R-->>O: "Movimentação registrada. Novo saldo: N"
    end
```

## Decisões técnicas

| Decisão | Motivo |
|---|---|
| **Python + NumPy** no núcleo | Linguagem prioritária da disciplina, com processamento numérico em código nativo |
| Ridge **implementado do zero** (sem scikit-learn) | Mostra domínio do algoritmo e permite a versão em Python puro, a vetorizada, a em lote e a em GPU com a mesma matemática |
| **Multiprocessamento** em vez de threads | Em Python, o GIL impede threads de executar código Python em paralelo; processos usam todos os núcleos de verdade |
| **Motor em lote** com `xp` (NumPy ou CuPy) | O mesmo código roda na CPU e na GPU; resolver P sistemas de uma vez aproveita melhor o BLAS |
| **Flask** com Jinja2 | Leve, em Python (mesmo ecossistema do núcleo), simples de testar |
| **SQLite** | Nenhuma instalação para avaliar o projeto; o SQL é padrão e migra para PostgreSQL com poucas mudanças |
| JavaScript só na interface (Chart.js) | Segue a orientação da disciplina: JS apenas como tecnologia complementar de interface |

## Segurança

- Senhas com hash (`werkzeug.security`), nunca em texto.
- Sessão assinada, cookie `HttpOnly` e `SameSite=Lax`.
- Token CSRF em todos os formulários; a API exige `Content-Type: application/json`.
- Autorização em todas as rotas (`login_obrigatorio`, `perfil_minimo`), não apenas escondendo menus.
- SQL sempre parametrizado; *redirect* após o login só para caminhos internos.
- Auditoria de logins (inclusive os que falharam), movimentações, cadastros e previsões.
