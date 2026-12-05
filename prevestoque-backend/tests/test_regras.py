"""Testes das regras de negócio do estoque e da sugestão de compra."""

from datetime import date, timedelta

import pytest

from prevestoque.servicos.compras import calcular_sugestao, dias_de_cobertura
from prevestoque.servicos.estoque import RegraNegocioError, registrar_movimentacao


def usuario(db, perfil):
    return db.execute("SELECT * FROM usuarios WHERE perfil = ?", (perfil,)).fetchone()


def saldo(db, pid):
    return db.execute("SELECT estoque_atual FROM produtos WHERE id = ?", (pid,)).fetchone()[0]


def test_entrada_e_saida_atualizam_saldo(db):
    op = usuario(db, "operador")
    inicial = saldo(db, 1)
    registrar_movimentacao(db, 1, "entrada", 10, op)
    registrar_movimentacao(db, 1, "saida", 4, op)
    assert saldo(db, 1) == inicial + 6


def test_saida_maior_que_saldo_e_recusada(db):
    op = usuario(db, "operador")
    with pytest.raises(RegraNegocioError, match="insuficiente"):
        registrar_movimentacao(db, 1, "saida", saldo(db, 1) + 1, op)


@pytest.mark.parametrize("qtd", [0, -5, "abc"])
def test_quantidade_invalida(db, qtd):
    with pytest.raises(RegraNegocioError):
        registrar_movimentacao(db, 1, "entrada", qtd, usuario(db, "operador"))


def test_operador_nao_pode_ajustar(db):
    with pytest.raises(RegraNegocioError, match="gerentes"):
        registrar_movimentacao(db, 1, "ajuste", -1, usuario(db, "operador"), observacao="quebra")


def test_ajuste_exige_justificativa(db):
    with pytest.raises(RegraNegocioError, match="justificativa"):
        registrar_movimentacao(db, 1, "ajuste", -1, usuario(db, "gerente"))


def test_ajuste_do_gerente(db):
    antes = saldo(db, 1)
    registrar_movimentacao(db, 1, "ajuste", -2, usuario(db, "gerente"), observacao="Avaria")
    assert saldo(db, 1) == antes - 2


def test_data_futura_recusada(db):
    amanha = (date.today() + timedelta(days=1)).isoformat()
    with pytest.raises(RegraNegocioError, match="futuro"):
        registrar_movimentacao(db, 1, "entrada", 1, usuario(db, "operador"), data=amanha)


def test_produto_inativo_nao_movimenta(db):
    db.execute("UPDATE produtos SET ativo = 0 WHERE id = 1")
    db.commit()
    with pytest.raises(RegraNegocioError, match="inativo"):
        registrar_movimentacao(db, 1, "entrada", 1, usuario(db, "operador"))


def test_movimentacao_gera_log(db):
    registrar_movimentacao(db, 1, "entrada", 3, usuario(db, "operador"))
    assert db.execute("SELECT COUNT(*) FROM logs WHERE acao = 'mov_entrada'").fetchone()[0] == 1


def test_dias_de_cobertura():
    assert dias_de_cobertura(25, [10, 10, 10, 10]) == 2
    assert dias_de_cobertura(100, [1, 1, 1]) is None


def test_sugestao_urgente_quando_abaixo_do_ponto_de_pedido():
    s = calcular_sugestao(estoque=20, previsao=[10.0] * 30, prazo=5, sigma=2.0)
    # segurança = 1,65·2·√5 ≈ 7,38; ponto = 50 + 7,38; compra = 190 + 7,38 − 20 → 178
    assert s["status"] == "urgente"
    assert s["quantidade"] == 178
    assert s["ponto_pedido"] == pytest.approx(57.38, abs=0.01)


def test_sugestao_ok_com_estoque_alto():
    s = calcular_sugestao(estoque=1000, previsao=[10.0] * 30, prazo=5, sigma=2.0)
    assert s["status"] == "ok" and s["quantidade"] == 0
