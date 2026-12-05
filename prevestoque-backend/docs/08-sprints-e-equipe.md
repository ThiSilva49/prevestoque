# 08 · Sprints, equipe e orientações

## Equipe · Ciência da Computação · Turma 8NA

| Papel | Responsabilidade | Partes do projeto | Integrante |
|---|---|---|---|
| **Scrum Master** | Organiza as reuniões, acompanha as entregas e prepara as orientações | Quadro de tarefas, atas, este documento | Thiago Fernando Fabricio da Silva |
| **Product Owner** | Levanta e prioriza os requisitos e valida com "o cliente" (lojista) | `docs/01`, `docs/02` | Kaio Vitor Mariano da Silva |
| **Dev Backend / IA** | Lógica de negócio, API e núcleo computacional | `nucleo/`, `prevestoque/servicos/`, `rotas/api.py`, `benchmark.py` | Gustavo Wallace Sousa e Silva e Kaio Vitor Mariano da Silva |
| **Dev Frontend** | Telas, gráficos e usabilidade | `prevestoque/templates/`, `static/` | Thiago Fernando Fabricio da Silva |
| **Banco de Dados e Documentação** | Modelagem, dados de demonstração, documentação e testes | `schema.sql`, `seed.py`, `tests/`, `docs/` | Jonathan César Gomes Freire Sínicio |

> Os papéis servem para organizar a equipe. **Todos** devem fazer commits no GitHub e saber explicar o sistema inteiro na banca, principalmente o núcleo de IA.

## Plano de sprints

| Sprint | Entregas | Evidência no GitHub |
|---|---|---|
| **1** · Equipe, tema e requisitos | Formação da equipe, escolha do problema, requisitos e regras de negócio | `docs/01-requisitos.md` |
| **2** · Casos de uso, banco e protótipo | Casos de uso, modelo ER, protótipo das telas | `docs/02`, `docs/04`, `schema.sql`, `templates/` |
| **3** · Arquitetura, GitHub e ambiente | Estrutura em camadas, repositório, ambiente virtual, `requirements.txt` | `docs/03`, estrutura de pastas, `iniciar.bat` |
| **4** · Login e banco funcionando | Autenticação, perfis, cadastros, movimentações com regras | `auth.py`, `servicos/estoque.py`, `tests/test_regras.py` |
| **5** · Núcleo de IA | Modelo Ridge em Python puro e NumPy, validação e previsões na tela | `nucleo/modelo_*.py`, `rotas/ia.py` |
| **6** · Otimização | Multiprocessamento, motor em lote/GPU, benchmark, sugestão de compra | `nucleo/motores.py`, `modelo_lote.py`, `benchmark.py` |
| **Final** · Banca | Relatórios, testes completos, documentação, vídeos | `docs/05`–`09`, vídeos publicados |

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
| Regras de negócio | `servicos/estoque.py`, `servicos/compras.py` (RN01–RN14) |
| Diferentes perfis de usuários | Operador, Gerente e Administrador |
| Integração entre módulos | Estoque → previsão (IA) → sugestão de compra → relatórios |
| Funcionalidades completas | CRUDs, busca, filtros, paginação, relatórios, exportação, API, auditoria |
| Documentação | `docs/` (9 documentos) + README |
| Testes | 35 testes automatizados (`tests/`) |
| IA / otimização / paralelismo / alto desempenho / GPU | `nucleo/`: Ridge do zero, vetorização, multiprocessamento, tensores em lote, CuPy/CUDA |
| Python / C / C++ no núcleo | Núcleo 100% Python + NumPy (JS apenas na interface, via Chart.js) |
| Git + GitHub | Repositório do projeto |
| Não é CRUD simples, landing page ou site estático | O valor está na previsão e na sugestão de compra |
