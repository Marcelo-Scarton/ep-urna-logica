"""Testes da Fase 4. Regras em docs/02-regras.md, seções 4.1–4.6."""

import pytest

from urna.core.cofre import Classificacao
from urna.core.mapas import AUTENTICACAO
from urna.game.fase4 import ConsultaAoCofre, Fase4

COMPLETA = ("posicao", "pistas", "creditos")


def explorada(componentes=COMPLETA):
    fase = Fase4()
    assert fase.explorar(componentes).ok
    fase.executar_tudo()
    return fase


@pytest.mark.parametrize(
    "componentes, invalido",
    [((), "ao menos um"), (("energia",), "desconhecido"), (("posicao", "posicao"), "duas vezes")],
)
def test_chave_invalida(componentes, invalido):
    resultado = Fase4().explorar(componentes)
    assert not resultado.ok and invalido in resultado.mensagem


def test_componentes_em_ordem_canonica():
    fase = Fase4()
    fase.explorar(("creditos", "posicao"))
    assert fase.componentes == ("posicao", "creditos")


def test_passo_a_passo_revela_a_bfs():
    fase = Fase4()
    fase.explorar(COMPLETA)
    primeiro = fase.proximo_passo()
    assert primeiro.no.estado.posicao == "A"
    assert [g.no.estado.posicao for g in primeiro.gerados] == ["B", "C"]
    assert all(g.classificacao is Classificacao.NOVO for g in primeiro.gerados)
    assert [e.posicao for e in primeiro.fronteira] == ["B", "C"]
    assert fase.fala_da_iris() is None  # ainda não terminou
    while fase.proximo_passo() is not None:
        pass
    assert fase.terminou and fase.fala_da_iris()


def test_so_posicao_falha_e_a_iris_explica():
    fase = explorada(("posicao",))
    assert not fase.exploracao.encontrou
    assert "Não encontrei rota" in fase.fala_da_iris()
    assert not fase.exploracao_bem_sucedida


def test_posicao_e_pistas_encontra_com_sorte():
    fase = explorada(("posicao", "pistas"))
    assert "tive sorte" in fase.fala_da_iris()
    assert not fase.exploracao_bem_sucedida


def test_chave_completa_sem_colisoes():
    fase = explorada()
    assert fase.exploracao_bem_sucedida
    assert "nenhuma colisão" in fase.fala_da_iris()


def test_portas_nao_acrescentam_distincao():
    fase = explorada(COMPLETA + ("portas",))
    assert fase.exploracao_bem_sucedida
    assert "não acrescentaram distinção" in fase.fala_da_iris()
    assert fase.exploracao.cofre.inseridos == explorada().exploracao.cofre.inseridos


def test_colisoes_aparecem_nos_passos():
    fase = explorada(("posicao",))
    classificacoes = {g.classificacao for p in fase.exploracao.passos for g in p.gerados}
    assert Classificacao.COLISAO in classificacoes


def test_rotacoes_registradas_para_exibicao():
    fase = explorada()
    assert len(fase.exploracao.cofre.arvore.eventos) == fase.exploracao.rotacoes > 0


# --- Consultas e selo -----------------------------------------------------------------------


def test_consulta_antes_do_sucesso_e_recusada():
    assert not explorada(("posicao",)).consultar("A", frozenset(), 6).ok


def test_consultas_existente_e_inexistente_conquistam_o_selo():
    fase = explorada()
    visitado = fase.consultar("H", frozenset({AUTENTICACAO}), 2)
    assert isinstance(visitado, ConsultaAoCofre) and visitado.encontrado
    assert visitado.caminho[-1] == ("H", (AUTENTICACAO,), 2)
    assert not fase.selo
    nunca = fase.consultar("F", frozenset(), 6)
    assert not nunca.encontrado and nunca.caminho
    assert fase.selo


def test_consulta_a_sistema_desconhecido():
    assert not explorada().consultar("Z", frozenset(), 1).ok


def test_nova_exploracao_zera_as_consultas():
    fase = explorada()
    fase.consultar("H", frozenset({AUTENTICACAO}), 2)
    fase.explorar(COMPLETA)
    assert not fase.consultou_existente and not fase.terminou


def test_reiniciar_remove_selo():
    fase = explorada()
    fase.consultar("H", frozenset({AUTENTICACAO}), 2)
    fase.consultar("F", frozenset(), 6)
    fase.reiniciar()
    assert not fase.selo and fase.exploracao is None
