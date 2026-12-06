"""Testes da navegação manual (Fase 3 e passo 4 da Fase 5). Regras em docs/02-regras.md, seção 3.4."""

import pytest

from urna.core.mapas import AUTENTICACAO
from urna.game.fase3 import Fase3


def mover(fase, *destinos):
    return [fase.mover(d) for d in destinos]


def test_estado_inicial():
    nav = Fase3().navegacao
    assert nav.estado.posicao == "A" and nav.estado.creditos == 6
    assert nav.caminho == ["A"] and nav.portas_liberadas == frozenset()


def test_rota_leste_conquista_o_selo():
    fase = Fase3()
    jogadas = mover(fase, "B", "H", "D", "H", "F")
    assert all(j.acao.ok for j in jogadas)
    assert jogadas[2].movimento.pista_coletada == AUTENTICACAO
    assert jogadas[-1].chegou_agora and fase.selo
    assert fase.navegacao.caminho == ["A", "B", "H", "D", "H", "F"]
    assert fase.navegacao.creditos_gastos == 5
    assert fase.navegacao.portas_liberadas == {"F"}


def test_recusa_nao_altera_estado_nem_historico():
    fase = Fase3()
    mover(fase, "B", "H")
    antes = (fase.navegacao.estado, fase.navegacao.caminho)
    jogada = fase.mover("F")
    assert not jogada.acao.ok and jogada.movimento.regra == "M2"
    assert (fase.navegacao.estado, fase.navegacao.caminho) == antes


def test_sistema_desconhecido():
    assert not Fase3().mover("Z").acao.ok


def test_desfazer_devolve_creditos():
    fase = Fase3()
    mover(fase, "B", "H")
    jogada = fase.desfazer()
    assert jogada.acao.ok
    assert fase.navegacao.estado.posicao == "B" and fase.navegacao.estado.creditos == 5


def test_desfazer_sem_movimentos():
    assert not Fase3().desfazer().acao.ok


def test_desfazer_perde_a_pista_coletada():
    fase = Fase3()
    mover(fase, "B", "H", "D")
    fase.desfazer()
    assert AUTENTICACAO not in fase.navegacao.estado.pistas


def test_aviso_de_trecho_repetido():
    fase = Fase3()
    j1, j2 = mover(fase, "B", "A")
    assert j1.aviso is None
    assert "já esteve em Central de Auditoria com as mesmas pistas" in j2.aviso


def test_voltar_a_h_com_nova_pista_nao_e_repeticao():
    fase = Fase3()
    *_, volta = mover(fase, "B", "H", "D", "H")
    assert volta.aviso is None


def test_impasse_detectado_pela_dfs():
    fase = Fase3()
    ida, volta = mover(fase, "B", "A")  # de volta a A com 4 créditos; a rota mínima de A custa 5
    assert ida.impasse is None
    assert "Não há mais rota até o Centro de Validação" in volta.impasse


def test_desfazer_sai_do_impasse():
    fase = Fase3()
    mover(fase, "B", "A")
    fase.desfazer()
    assert fase.navegacao.impasse() is None


def test_depois_do_selo_nao_ha_movimento_nem_desfazer():
    fase = Fase3()
    mover(fase, "B", "H", "D", "H", "F")
    assert not fase.mover("H").acao.ok
    assert not fase.desfazer().acao.ok


def test_reiniciar_remove_selo():
    fase = Fase3()
    mover(fase, "B", "H", "D", "H", "F")
    fase.reiniciar()
    assert not fase.selo and fase.navegacao.caminho == ["A"]


@pytest.mark.parametrize(
    "caminho, regra",
    [(("B", "H", "F"), "M2"), (("B", "H", "D", "G"), "M2"), (("B", "C", "E", "G", "D", "H", "F"), "M3")],
    ids=["T1", "T2", "T3"],
)
def test_cenarios_t1_t3_recusados_no_modo_manual(caminho, regra):
    fase = Fase3()
    jogadas = mover(fase, *caminho)
    assert jogadas[-1].movimento.regra == regra
    assert all(j.acao.ok for j in jogadas[:-1])
