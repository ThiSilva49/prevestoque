# 08 - Sprints, equipe e orientações

## Equipe - Ciência da Computação - Turma 8NA

| Papel | Responsabilidade | Partes do projeto | Integrante |
|---|---|---|---|
| **Banco de Dados** | Modelagem e base de demonstração | `prevestoque-banco` | Thiago Fernando Fabricio da Silva |
| **Frontend** | Telas, gráficos e usabilidade | `prevestoque-frontend` | Jonathan César Gomes Freire Sínicio |
| **Backend** | Regras de negócio, API, testes e documentação | `prevestoque-backend` | Gustavo Wallace Sousa e Silva |
| **Inteligência Artificial** | Núcleo de previsão, otimização e benchmark | `prevestoque-ia` | Kaio Vitor Mariano da Silva |

> Os papéis servem para organizar a equipe. **Todos** devem fazer commits no GitHub e saber explicar o sistema inteiro no vídeo de apresentação, principalmente o núcleo de IA.

## Plano de sprints

| Sprint | Entregas | Evidência no GitHub |
|---|---|---|
| **1** - Equipe, tema e requisitos | Formação da equipe, escolha do problema, requisitos e regras de negócio | `docs/01-requisitos.md` |
| **2** - Casos de uso, banco e protótipo | Casos de uso, modelo ER, protótipo das telas | `docs/02`, `docs/04`, `schema.sql`, `templates/` |
| **3** - Arquitetura, GitHub e ambiente | Estrutura em camadas, repositório, ambiente virtual, `requirements.txt` | `docs/03`, estrutura de pastas, `iniciar.bat` |
| **4** - Login e banco funcionando | Autenticação, perfis, cadastros, movimentações com regras | `auth.py`, `servicos/estoque.py`, `tests/test_regras.py` |
| **5** - Núcleo de IA | Modelo Ridge em Python puro e NumPy, validação e previsões na tela | `nucleo/modelo_*.py`, `rotas/ia.py` |
| **6** - Otimização | Multiprocessamento, motor em lote/GPU, benchmark, sugestão de compra | `nucleo/motores.py`, `modelo_lote.py`, `benchmark.py` |
| **Final** - Vídeo de apresentação | Relatórios, testes completos, documentação e vídeo | `docs/05` a `10`, vídeo publicado |

## Checklist de cada orientação semanal

Levar sempre (a professora não aceita orientação só com slides):

- [ ] Repositório GitHub atualizado, com commits de **todos** os integrantes
- [ ] Sistema rodando ao vivo, mostrando o que mudou desde a última orientação
- [ ] Dificuldades encontradas e o que foi feito sobre elas
- [ ] Planejamento da próxima sprint (quem faz o quê)

## Cobertura dos requisitos da disciplina

| Exigência (Aula 01) | Onde está no PrevEstoque |
|---|---|
| Autenticação | `auth.py`: login, sessão, senhas com hash |
| Banco de dados e persistência | SQLite, `schema.sql` |
| Regras de negócio | `servicos/estoque.py`, `servicos/compras.py` (RN01 a RN14) |
| Diferentes perfis de usuários | Operador, Gerente e Administrador |
| Integração entre módulos | Estoque, previsão (IA), sugestão de compra e relatórios |
| Funcionalidades completas | CRUDs, busca, filtros, paginação, relatórios, exportação, API, auditoria |
| Documentação | `docs/` (10 documentos, incluindo os manuais do usuário e técnico) + README |
| Testes | 35 testes automatizados (`tests/`) |
| IA / otimização / paralelismo / alto desempenho / GPU | `nucleo/`: Ridge do zero, vetorização, multiprocessamento, tensores em lote, CuPy/CUDA |
| Python / C / C++ no núcleo | Núcleo 100% Python + NumPy (JS apenas na interface, via Chart.js) |
| Git + GitHub | Repositório do projeto |
| Não é CRUD simples, landing page ou site estático | O valor está na previsão e na sugestão de compra |
