"""Testes do sistema web: autenticação, perfis de acesso, telas, API e integração com a IA."""

import pytest

PAGINAS = {
    "operador": ["/", "/produtos/", "/produtos/1", "/movimentacoes/", "/movimentacoes/nova"],
    "gerente": ["/ia/previsoes", "/ia/compras", "/ia/benchmark", "/relatorios/", "/cadastros/fornecedores",
                "/cadastros/categorias", "/produtos/novo", "/relatorios/exportar"],
    "admin": ["/admin/usuarios", "/admin/logs", "/admin/usuarios/novo"],
}


def test_sem_login_redireciona(client):
    r = client.get("/produtos/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_api_sem_login_retorna_401(client):
    assert client.get("/api/produtos").status_code == 401


def test_login_invalido(client):
    r = client.post("/login", data={"email": "admin@prevestoque.com", "senha": "errada"})
    assert "incorretos" in r.get_data(as_text=True)


@pytest.mark.parametrize("perfil", ["operador", "gerente", "admin"])
def test_paginas_por_perfil(client, como, perfil):
    como(client, perfil)
    niveis = ["operador", "gerente", "admin"]
    for nivel, urls in PAGINAS.items():
        esperado = 200 if niveis.index(perfil) >= niveis.index(nivel) else 403
        for url in urls:
            assert client.get(url).status_code == esperado, (perfil, url)


def test_csrf_bloqueia_formulario_sem_token(app):
    app.config["CSRF_ATIVO"] = True
    c = app.test_client()
    assert c.post("/login", data={"email": "x", "senha": "y"}).status_code == 400


def test_fluxo_completo_previsao_e_compra(client, como):
    como(client, "gerente")
    r = client.post("/ia/previsoes", data={"modo": "numpy_lote"}, follow_redirects=True)
    assert "Previsões geradas para 6 produtos" in r.get_data(as_text=True)
    prev = client.get("/api/produtos/1/previsao").get_json()
    assert len(prev["previsao"]) == 30 and len(prev["datas"]) == 30
    assert client.get("/ia/compras").status_code == 200
    csv = client.get("/ia/compras?formato=csv")
    assert csv.mimetype == "text/csv"
    assert client.get("/produtos/1").status_code == 200


def test_benchmark_pela_interface(client, como):
    como(client, "gerente")
    r = client.post("/ia/benchmark", data={"modos": ["python_puro", "numpy", "numpy_lote"], "n_produtos": 2},
                    follow_redirects=True)
    texto = r.get_data(as_text=True)
    assert "Benchmark concluído" in texto and "resultados idênticos" in texto


def test_api_movimentacao(client, como):
    como(client, "operador")
    r = client.post("/api/movimentacoes", json={"produto_id": 1, "tipo": "entrada", "quantidade": 5})
    assert r.status_code == 201 and r.get_json()["saldo"] > 0
    r = client.post("/api/movimentacoes", json={"produto_id": 1, "tipo": "saida", "quantidade": 10 ** 7})
    assert r.status_code == 422
    assert client.post("/api/movimentacoes", data={"produto_id": 1}).status_code == 415
    assert client.get("/api/compras/sugestoes").status_code == 403


def test_criar_produto_e_validacoes(client, como):
    como(client, "gerente")
    dados = {"sku": "tst-1", "nome": "Produto Teste", "preco_custo": "2,50", "preco_venda": "4,00", "estoque_minimo": "3"}
    r = client.post("/produtos/novo", data=dados, follow_redirects=True)
    assert "Produto salvo" in r.get_data(as_text=True)
    r = client.post("/produtos/novo", data=dados, follow_redirects=True)
    assert "Já existe um produto com este SKU" in r.get_data(as_text=True)
    r = client.post("/produtos/novo", data=dict(dados, sku="TST-2", preco_venda="1"), follow_redirects=True)
    assert "não pode ser menor" in r.get_data(as_text=True)


def test_admin_nao_pode_se_desativar(client, como):
    como(client, "admin")
    r = client.post("/admin/usuarios/1", data={"nome": "Adm", "email": "admin@prevestoque.com", "perfil": "admin"},
                    follow_redirects=True)
    assert "não pode desativar" in r.get_data(as_text=True)


def test_usuario_desativado_nao_entra(client, como, db):
    db.execute("UPDATE usuarios SET ativo = 0 WHERE perfil = 'operador'")
    db.commit()
    r = como(client, "operador")
    assert "desativado" in r.get_data(as_text=True)
