# Manual Técnico

Este manual reúne as informações técnicas para quem vai instalar, manter ou evoluir o PrevEstoque. Os detalhes de cada assunto estão nos documentos indicados em cada seção.

## 1. Visão geral

O PrevEstoque é um sistema web de controle de estoque com previsão de demanda e sugestão de compra para o pequeno varejo. Requisitos, perfis e regras de negócio estão em [01 - Visão geral e requisitos](prevestoque-backend/docs/01-requisitos.md) e os casos de uso em [02 - Casos de uso](prevestoque-backend/docs/02-casos-de-uso.md).

## 2. Tecnologias

| Camada | Tecnologia | Versão |
|---|---|---|
| Linguagem | Python | 3.10 ou mais recente (testado no 3.11) |
| Web | Flask com Jinja2 | 2.2 ou mais recente |
| Banco de dados | SQLite | incluso no Python |
| Cálculo numérico | NumPy | 1.24 ou mais recente |
| GPU (opcional) | CuPy para CUDA 12 | 13 ou mais recente |
| Interface | Bootstrap 5 e Chart.js | carregados pela página |
| Testes | Pytest | 7 ou mais recente |

## 3. Estrutura do repositório

| Pasta | Conteúdo |
|---|---|
| `prevestoque-backend/` | Aplicação Flask (`app.py`), rotas, autenticação, regras de negócio, API, testes e documentação |
| `prevestoque-backend/prevestoque/rotas/` | Telas e API: painel, produtos, movimentações, cadastros, IA, relatórios, admin e api |
| `prevestoque-backend/prevestoque/servicos/` | Regras de negócio: estoque, previsão, compras e auditoria |
| `prevestoque-frontend/` | Templates Jinja2 (`templates/`) e arquivos estáticos (`static/`) |
| `prevestoque-banco/` | Base SQLite de demonstração (`prevestoque.db`) |
| `prevestoque-ia/` | Núcleo de previsão (`nucleo/`) e benchmark de linha de comando |
| `imagens/` | Telas usadas no README |
| `iniciar.bat` | Instala e inicia o sistema no Windows |

A arquitetura em camadas e os fluxos principais estão em [03 - Arquitetura](prevestoque-backend/docs/03-arquitetura.md).

## 4. Instalação e execução

### Forma rápida (Windows)

Dê dois cliques em `iniciar.bat`. Ele cria o ambiente virtual em `prevestoque-backend/.venv`, instala as dependências, gera um banco de demonstração em `prevestoque-backend/instance/` (se ainda não existir) e abre o sistema em `http://127.0.0.1:5000`.

### Passo a passo

```powershell
git clone https://github.com/ThiSilva49/prevestoque.git
cd prevestoque\prevestoque-backend
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH="..\prevestoque-ia"
python app.py
```

Opções do `app.py`:

| Opção | Efeito |
|---|---|
| `--reset` | Apaga e recria o banco de demonstração |
| `--porta 8080` | Usa outra porta (padrão 5000) |
| `--sem-navegador` | Não abre o navegador automaticamente |

## 5. Configuração

| Variável de ambiente | Uso | Padrão |
|---|---|---|
| `PYTHONPATH` | Deve incluir a pasta `prevestoque-ia`, onde está o núcleo de previsão | não definido |
| `PREVESTOQUE_DB` | Caminho do arquivo do banco SQLite | `prevestoque-backend/instance/prevestoque.db` |
| `PREVESTOQUE_SECRET` | Chave que assina as sessões. Obrigatória em produção | gerada e guardada em `instance/secret_key` |
| `PREVESTOQUE_FRONTEND_DIR` | Pasta do frontend, se estiver em outro lugar | `../prevestoque-frontend` |

Se o arquivo do banco não existir, o sistema cria as tabelas, gera 2 anos de vendas simuladas e as previsões iniciais. Para usar a base pronta do repositório, aponte `PREVESTOQUE_DB` para `..\prevestoque-banco\prevestoque.db`.

## 6. Banco de dados

SQLite com chaves estrangeiras ativas. São 8 tabelas: `usuarios`, `categorias`, `fornecedores`, `produtos`, `movimentacoes`, `previsoes`, `benchmarks` e `logs`. O script fica em `prevestoque-backend/prevestoque/schema.sql` e os dados de demonstração são gerados por `seed.py`.

O diagrama entidade-relacionamento, o dicionário de dados e as consultas usadas pela IA estão em [04 - Banco de dados](prevestoque-backend/docs/04-banco-de-dados.md).

## 7. Componente de IA e otimização

- Modelo de regressão Ridge implementado pela equipe, com 14 variáveis por produto.
- O lambda é escolhido por validação cruzada temporal e o erro é medido nos últimos 28 dias.
- A previsão de 30 dias alimenta a sugestão de compra (estoque de segurança e ponto de pedido).
- O mesmo cálculo roda em quatro motores: Python puro, NumPy, multiprocessamento e em lote (com opção de GPU).

Detalhes, fórmulas e resultados dos benchmarks em [05 - IA e otimização](prevestoque-backend/docs/05-ia-e-otimizacao.md).

Para rodar o benchmark pela linha de comando:

```powershell
cd prevestoque-ia
python benchmark.py --produtos 10 50 200 1000
```

## 8. API REST

Endpoints em JSON que usam a mesma sessão do sistema web: indicadores, produtos, previsão por produto, sugestões de compra e registro de movimentações. Exemplos de requisição e resposta em [06 - API](prevestoque-backend/docs/06-api.md).

## 9. Segurança

- Senhas guardadas apenas como hash (Werkzeug).
- Sessão assinada, com cookie `HttpOnly` e `SameSite=Lax`.
- Token CSRF em todos os formulários; a API aceita apenas JSON.
- Controle de acesso por perfil em todas as rotas.
- Consultas SQL sempre parametrizadas.
- Auditoria de logins, movimentações, cadastros e previsões.

## 10. Testes

```powershell
cd prevestoque-backend
$env:PYTHONPATH="..\prevestoque-ia"
pytest
```

São 35 testes automatizados que cobrem o núcleo de previsão, as regras de negócio, as telas por perfil e a API. Cada teste usa um banco temporário, sem alterar o banco de demonstração. A lista completa está em [07 - Testes](prevestoque-backend/docs/07-testes.md).

## 11. Manutenção

- **Novo produto ou fornecedor:** pelas telas de cadastro, com perfil de gerente.
- **Recriar a base de demonstração:** `python app.py --reset`.
- **Backup:** copie o arquivo `.db` indicado em `PREVESTOQUE_DB` com o sistema parado.
- **Mudanças no banco:** altere o `schema.sql` do backend e recrie a base.
- **Produção:** defina `PREVESTOQUE_SECRET` e use um servidor WSGI (por exemplo, Waitress) no lugar do servidor de desenvolvimento do Flask.

## 12. Limitações conhecidas

- Os dados de demonstração são simulados.
- Produtos com menos de 154 dias de histórico não recebem previsão.
- O motor de GPU não foi executado em uma placa NVIDIA durante o desenvolvimento.
- Dias em que o produto ficou sem estoque contam como venda zero, o que pode subestimar a demanda.
