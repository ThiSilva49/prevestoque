# PrevEstoque

**Sistema web de controle de estoque com previsão de demanda e sugestão de compra para o pequeno varejo.**

O PrevEstoque foi desenvolvido para ajudar pequenos estabelecimentos a organizar seus estoques e planejar melhor suas compras.

Além de registrar entradas e saídas, o sistema utiliza o histórico de vendas para estimar a demanda dos próximos 30 dias. Com essas informações, calcula quando um produto precisa ser reposto e apresenta uma sugestão de quantidade para compra.

## Sobre o projeto

Em pequenos mercados, mercearias e farmácias, muitas decisões de compra ainda são feitas com base na experiência do responsável pelo estabelecimento.

Isso pode causar dois problemas: a falta de produtos antes da chegada de uma nova reposição ou o acúmulo de mercadorias que demoram para ser vendidas.

O PrevEstoque foi desenvolvido para trabalhar com essas duas situações, utilizando os dados de movimentação do estoque para auxiliar no planejamento das compras.

Nos testes realizados com a base de demonstração, o modelo apresentou um erro 22% menor que a média móvel de 28 dias, obtendo resultados melhores em 30 dos 36 produtos avaliados.

## Telas do sistema

### Painel

Visão geral com faturamento, valor em estoque, produtos abaixo do mínimo e gráficos de vendas.

![Painel](imagens/painel.png)

### Previsão de demanda

Resultado do treinamento do modelo, com a comparação do erro de cada produto em relação à média móvel.

![Previsão de demanda](imagens/previsao-de-demanda.png)

### Histórico e previsão de um produto

Vendas reais e previsão dos próximos 30 dias, junto com a sugestão de compra do produto.

![Histórico e previsão de um produto](imagens/produto-previsao.png)

### Sugestão de compra

Produtos classificados como urgentes ou a planejar, com ponto de pedido, quantidade e custo estimado.

![Sugestão de compra](imagens/sugestao-de-compra.png)

### Desempenho do processamento

Comparação de tempo entre os motores de processamento executada pelo próprio sistema.

![Desempenho do processamento](imagens/desempenho.png)

## Tecnologias utilizadas

| Área | Tecnologias |
|---|---|
| Backend | Python, Flask |
| Frontend | Jinja2, Bootstrap 5, Chart.js |
| Banco de dados | SQLite |
| Processamento numérico | NumPy |
| GPU (opcional) | CuPy, CUDA |
| Testes | Pytest |

## Funcionalidades

### Controle de estoque

- Dashboard com faturamento dos últimos 30 dias e valor total em estoque.
- Cadastro de produtos e categorias.
- Cadastro de fornecedores e prazos de entrega.
- Registro de entradas, saídas e ajustes de inventário.
- Histórico de movimentações com filtros.
- Alertas relacionados ao estoque dos produtos.

### Previsão de demanda e compras

- Previsão diária de vendas para os próximos 30 dias.
- Análise individual do histórico de cada produto.
- Comparação do erro do modelo com a média móvel.
- Cálculo do ponto de pedido.
- Cálculo do estoque de segurança.
- Sugestão de quantidade e custo estimado da compra.
- Exportação das sugestões em CSV.
- Comparação de desempenho entre os motores de processamento.

### Relatórios

- Relatório de receitas.
- Análise de margens.
- Ranking de produtos.
- Curva ABC.
- Exportação dos relatórios em CSV.

### Segurança e administração

- Três perfis de acesso: Operador, Gerente e Administrador.
- Senhas armazenadas com hash.
- Proteção CSRF.
- Consultas SQL parametrizadas.
- Registro de auditoria de logins, movimentações, cadastros e previsões.
- API REST com respostas em JSON.

## Como funciona a previsão

O PrevEstoque utiliza um modelo de regressão Ridge implementado pela própria equipe, sem depender do Scikit-learn para realizar os cálculos.

O modelo analisa o histórico de vendas de cada produto e utiliza 14 variáveis para identificar padrões que podem influenciar a demanda.

| Variável | Informação utilizada |
|---|---|
| `lag_1` | Vendas do dia anterior |
| `lag_7` | Vendas de sete dias atrás |
| `lag_14` | Vendas de quatorze dias atrás |
| `media_7` | Média de vendas dos últimos sete dias |
| `media_28` | Média de vendas dos últimos 28 dias |
| Dia da semana | Diferenças de vendas entre os dias da semana |
| `sazonal_sen` e `sazonal_cos` | Sazonalidade anual |
| `tendencia` | Crescimento ou queda das vendas |

A previsão dos 30 dias é recursiva. O resultado de um dia previsto é utilizado como entrada para calcular os dias seguintes.

Para avaliar o modelo, foram utilizados:

- Validação cruzada temporal para escolher o parâmetro de regularização.
- Separação dos últimos 28 dias para medir o erro.
- Comparação do MAE com a média móvel de 28 dias.

O erro estimado também é utilizado no cálculo do estoque de segurança:

`Estoque de segurança = 1,65 × σ × √prazo`

O fator 1,65 representa uma referência de nível de serviço aproximado de 95%, considerando as hipóteses utilizadas no cálculo.

## Otimização do processamento

Durante o desenvolvimento, também foram implementadas diferentes formas de executar os cálculos do modelo.

O objetivo foi comparar o desempenho de cada abordagem e verificar como o processamento poderia ser otimizado conforme a quantidade de produtos aumentasse.

Foram desenvolvidos cinco motores:

| Motor | Técnica utilizada |
|---|---|
| Python puro | Laços e eliminação de Gauss implementada manualmente |
| NumPy | Operações matriciais vetorizadas |
| Multiprocessamento | Distribuição dos produtos entre processos da CPU |
| Em lote | Processamento conjunto dos produtos em um tensor |
| GPU | Execução do processamento em lote com CuPy e CUDA |

Os testes verificam se os motores produzem resultados equivalentes, com diferença inferior a `10⁻⁸`.

### Resultados dos benchmarks

Os testes foram realizados com 730 dias de histórico por produto.

| Produtos | Python puro | NumPy | Multiprocessamento | Em lote |
|---:|---:|---:|---:|---:|
| 10 | 1,72 s | 0,115 s | 0,508 s | **0,046 s** |
| 50 | 9,46 s | 0,648 s | 0,903 s | **0,140 s** |
| 200 | ~38 s | 2,75 s | 1,31 s | **0,82 s** |
| 1000 | ~190 s | 13,2 s | **3,55 s** | 4,21 s |

O processamento em lote foi escolhido como padrão do sistema, pois apresentou o melhor desempenho para a quantidade de produtos típica de um pequeno estabelecimento. Com volumes muito grandes, como 1000 produtos, o multiprocessamento se mostrou mais rápido.

## Como executar o projeto

### Forma rápida

Depois de clonar ou baixar o repositório, dê dois cliques no arquivo `iniciar.bat`, na raiz do projeto. Ele cria o ambiente virtual, instala as dependências, gera uma base de demonstração e abre o sistema no navegador.

É necessário ter o Python 3.10 ou mais recente instalado.

### Passo a passo

As instruções abaixo consideram Windows e PowerShell.

### 1. Clonar o repositório

```powershell
git clone https://github.com/ThiSilva49/prevestoque.git
cd prevestoque\prevestoque-backend
```

### 2. Criar o ambiente virtual e instalar as dependências

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Configurar as variáveis de ambiente

```powershell
$env:PYTHONPATH="..\prevestoque-ia"
$env:PREVESTOQUE_DB="..\prevestoque-banco\prevestoque.db"
```

### 4. Iniciar a aplicação

```powershell
python app.py
```

Depois de iniciar, acesse:

`http://localhost:5000`

O repositório possui uma base de demonstração em `prevestoque-banco`. Caso o arquivo do banco não exista, o sistema cria uma nova base com dois anos de vendas simuladas e gera as previsões iniciais.

Outros comandos disponíveis:

```powershell
python app.py --reset
python app.py --porta 8080
```

### Usuários de demonstração

| Perfil | E-mail | Senha |
|---|---|---|
| Administrador | admin@prevestoque.com | admin123 |
| Gerente | gerente@prevestoque.com | gerente123 |
| Operador | operador@prevestoque.com | operador123 |

**Atenção:** esses usuários são destinados apenas à demonstração. Para utilização em produção, configure `PREVESTOQUE_SECRET` por variável de ambiente e utilize credenciais próprias.

### Executar os testes

Dentro da pasta `prevestoque-backend`:

```powershell
pytest
```

### Executar o benchmark

```powershell
cd ..\prevestoque-ia
python benchmark.py --produtos 10 50 200 1000
```

## Estrutura do projeto

O repositório está dividido em quatro diretórios principais:

```text
prevestoque/
├── prevestoque-backend/
│   ├── app.py
│   ├── prevestoque/
│   │   ├── rotas/
│   │   ├── servicos/
│   │   ├── auth.py
│   │   ├── schema.sql
│   │   └── seed.py
│   ├── tests/
│   └── docs/
│
├── prevestoque-frontend/
├── prevestoque-banco/
└── prevestoque-ia/
```

| Diretório | Responsabilidade |
|---|---|
| `prevestoque-backend` | Aplicação Flask, rotas, autenticação, regras de negócio, API e testes |
| `prevestoque-frontend` | Templates Jinja2, CSS e arquivos estáticos |
| `prevestoque-banco` | Banco SQLite utilizado na demonstração |
| `prevestoque-ia` | Modelo de previsão e motores de processamento |

## Documentação

| Documento | Conteúdo |
|---|---|
| [Manual do Usuário](prevestoque-backend/docs/09-manual-do-usuario.md) | Como usar cada tela do sistema |
| [Manual Técnico](prevestoque-backend/docs/10-manual-tecnico.md) | Tecnologias, estrutura, instalação, configuração, segurança, testes e manutenção |
| [Requisitos](prevestoque-backend/docs/01-requisitos.md) | Problema, objetivos, perfis, requisitos e regras de negócio |
| [Casos de uso](prevestoque-backend/docs/02-casos-de-uso.md) | Diagrama e descrição dos casos de uso |
| [Arquitetura](prevestoque-backend/docs/03-arquitetura.md) | Camadas do sistema, fluxos e decisões técnicas |
| [Banco de dados](prevestoque-backend/docs/04-banco-de-dados.md) | Modelo entidade-relacionamento e dicionário de dados |
| [IA e otimização](prevestoque-backend/docs/05-ia-e-otimizacao.md) | Modelo de previsão, validação e benchmarks |
| [API](prevestoque-backend/docs/06-api.md) | Endpoints REST e exemplos |
| [Testes](prevestoque-backend/docs/07-testes.md) | Testes automatizados e roteiro de demonstração |
| [Sprints e equipe](prevestoque-backend/docs/08-sprints-e-equipe.md) | Organização da equipe e das sprints |

O guia de instalação e execução está na seção [Como executar o projeto](#como-executar-o-projeto) e no Manual Técnico.

## Melhorias futuras

Alguns pontos que podem ser trabalhados em próximas versões:

- Validar o modelo com dados reais de estabelecimentos.
- Tratar dias sem estoque como dados faltantes, evitando subestimar a demanda.
- Testar o motor de GPU em uma placa NVIDIA.
- Implementar uma rotina de retreinamento do modelo.
- Adicionar migrações versionadas e backups automáticos.
- Ampliar os testes de interface e acessibilidade.
- Configurar logs e monitoramento para produção.

## Equipe

Projeto desenvolvido por alunos de **Ciência da Computação (Turma 8NA)**.

| Integrante | Papel | Parte do projeto |
|---|---|---|
| Thiago Fernando Fabricio da Silva | Banco de Dados | `prevestoque-banco` |
| Jonathan César Gomes Freire Sínicio | Frontend | `prevestoque-frontend` |
| Gustavo Wallace Sousa e Silva | Backend | `prevestoque-backend` |
| Kaio Vitor Mariano da Silva | Inteligência Artificial | `prevestoque-ia` |

---

⭐ Se este projeto foi útil ou interessante para você, deixe uma estrela no repositório!
