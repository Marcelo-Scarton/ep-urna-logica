"""Testes da triagem (Fase 2 e passo 3 da Fase 5). Regras em docs/02-regras.md, seções 2.1–2.4."""

from dataclasses import replace

import pytest

from urna.core.evidencia import Evidencia
from urna.game.fase2 import Fase2, evidencias_da_fase2
from urna.game.triagem import Destino, Origem, RegrasDeCustodia, Triagem

SOLUCAO = [
    "guardar_na_pilha",  # E1 espera
    "aceitar_da_fila",  # E2
    "quarentena_da_fila",  # E3
    "aceitar_da_fila",  # E4
    "aceitar_da_pilha",  # E1
    "quarentena_da_fila",  # E5
    "aceitar_da_fila",  # E6
]


def ids(estrutura):
    return [e.id_evidencia for e in estrutura]


def jogar(fase, acoes):
    return [fase.executar(a) for a in acoes]


# --- Regras ----------------------------------------------------------------------------------


def test_sequencia_esperada_decorre_das_regras():
    esperada = RegrasDeCustodia.sequencia_esperada(evidencias_da_fase2())
    assert ids(esperada) == ["E2", "E4", "E1", "E6"]


def test_evidencias_da_fase2_sao_jogaveis():
    assert RegrasDeCustodia.e_jogavel(evidencias_da_fase2())


def ev(id_, horario, valida=True):
    return Evidencia(id_, horario, valida)


@pytest.mark.parametrize(
    "chegada, jogavel",
    [
        ([ev("A", 1), ev("B", 2), ev("C", 3)], True),
        ([ev("A", 3), ev("B", 2), ev("C", 1)], True),  # tudo na pilha e sai invertido
        ([ev("A", 2), ev("B", 3), ev("C", 1)], False),  # padrão 2-3-1
        ([ev("A", 2), ev("X", 9, False), ev("B", 1)], True),  # inválida não atrapalha
    ],
)
def test_e_jogavel(chegada, jogavel):
    assert RegrasDeCustodia.e_jogavel(chegada) is jogavel


# --- Solução e selo ---------------------------------------------------------------------------


def test_solucao_do_exemplo_conquista_o_selo():
    fase = Fase2()
    jogadas = jogar(fase, SOLUCAO)
    assert all(j.acao.ok for j in jogadas)
    assert ids(fase.triagem.custodia) == ["E2", "E4", "E1", "E6"]
    assert ids(fase.triagem.quarentena) == ["E3", "E5"]
    assert jogadas[-1].concluida_agora and fase.selo
    assert all(j.impasse is None for j in jogadas)


def test_reiniciar_remove_selo_e_restaura_a_fila():
    fase = Fase2()
    jogar(fase, SOLUCAO)
    fase.reiniciar()
    assert not fase.selo
    assert ids(fase.triagem.fila) == ["E1", "E2", "E3", "E4", "E5", "E6"]
    assert fase.triagem.custodia.is_empty() and fase.triagem.historico.is_empty()


# --- Recusas (não alteram nenhuma estrutura) --------------------------------------------------


def foto(triagem):
    return [ids(x) for x in (triagem.fila, triagem.pilha, triagem.custodia, triagem.quarentena)]


@pytest.mark.parametrize(
    "preparo, acao, trecho",
    [
        ([], "aceitar_da_pilha", "pilha temporária está vazia"),
        ([], "quarentena_da_fila", "E1 tem assinatura válida"),
        (["guardar_na_pilha", "aceitar_da_fila"], "quarentena_da_fila", None),  # E3 inválida: aceita
        (["guardar_na_pilha", "aceitar_da_fila"], "aceitar_da_fila", "E3 tem assinatura inválida"),
        (["aceitar_da_fila"], "aceitar_da_fila", "E2 (17:05) não pode entrar: a custódia já termina em E1 (17:20)"),
        ([], "desfazer", "Nenhuma ação para desfazer"),
    ],
)
def test_recusas(preparo, acao, trecho):
    fase = Fase2()
    jogar(fase, preparo)
    antes = foto(fase.triagem)
    jogada = fase.executar(acao)
    if trecho is None:
        assert jogada.acao.ok
        return
    assert not jogada.acao.ok
    assert trecho in jogada.acao.mensagem
    assert foto(fase.triagem) == antes


def test_fila_vazia():
    fase = Fase2()
    jogar(fase, SOLUCAO)
    assert "fila de entrada está vazia" in fase.executar("guardar_na_pilha").acao.mensagem


def test_acao_desconhecida_e_recusada():
    jogada = Fase2().executar("pular")
    assert not jogada.acao.ok and "desconhecida" in jogada.acao.mensagem


# --- Impasse ----------------------------------------------------------------------------------


def test_impasse_por_horario_anterior_ao_fim_da_custodia():
    fase = Fase2()
    jogada = fase.executar("aceitar_da_fila")  # E1 (17:20) entra antes de E2, E4
    assert "Impasse: E2 (17:05) não poderá mais entrar" in jogada.impasse


def test_impasse_por_ordem_na_pilha():
    """A (horário 2) fica sob B (horário 3): A precisa entrar antes, mas só sai depois de B."""
    triagem = Triagem([ev("A", 2), ev("B", 3), ev("C", 1)])
    triagem.guardar_na_pilha()
    jogada = triagem.guardar_na_pilha()
    assert "está sob" in jogada.impasse


def test_pilha_em_ordem_nao_e_impasse():
    fase = Fase2()
    fase.executar("guardar_na_pilha")  # E1 (17:20)
    assert fase.executar("guardar_na_pilha").impasse is None  # E2 (17:05) por cima


# --- Desfazer ----------------------------------------------------------------------------------


@pytest.mark.parametrize("passos", range(1, len(SOLUCAO) + 1))
def test_desfazer_reverte_cada_acao_da_solucao(passos):
    fase = Fase2()
    jogar(fase, SOLUCAO[: passos - 1])
    antes = foto(fase.triagem)
    fase.executar(SOLUCAO[passos - 1])
    assert fase.executar("desfazer").acao.ok
    assert foto(fase.triagem) == antes


def test_desfazer_tudo_volta_ao_inicio_e_permite_refazer():
    fase = Fase2()
    jogar(fase, SOLUCAO[:4])
    for _ in range(4):
        assert fase.executar("desfazer").acao.ok
    assert foto(fase.triagem) == [["E1", "E2", "E3", "E4", "E5", "E6"], [], [], []]
    jogar(fase, SOLUCAO)
    assert fase.selo


def test_desfazer_sai_do_impasse():
    fase = Fase2()
    assert fase.executar("aceitar_da_fila").impasse
    fase.executar("desfazer")
    assert fase.triagem.impasse() is None


def test_custodia_esperada_e_calculada_pelas_regras_a_partir_das_evidencias():
    triagem = Fase2().triagem
    assert [e.id_evidencia for e in triagem.custodia_esperada] == ["E2", "E4", "E1", "E6"]
    invertidas = [replace(e, assinatura_valida=not e.assinatura_valida) for e in evidencias_da_fase2()]
    assert [e.id_evidencia for e in Triagem(invertidas).custodia_esperada] == ["E3", "E5"]


# --- Movimentação exposta para a interface (bônus: estruturas animadas) ----------------------


def test_jogada_aceita_informa_a_movimentacao():
    fase = Fase2()
    jogada = fase.executar("guardar_na_pilha")
    mov = jogada.movimentacao
    assert (mov.evidencia.id_evidencia, mov.origem, mov.destino) == ("E1", Origem.FILA, Destino.PILHA)
    assert not jogada.desfeita


def test_desfazer_informa_a_movimentacao_revertida():
    fase = Fase2()
    fase.executar("guardar_na_pilha")
    jogada = fase.executar("desfazer")
    assert jogada.desfeita and jogada.movimentacao.evidencia.id_evidencia == "E1"


def test_recusa_nao_tem_movimentacao():
    jogada = Fase2().executar("aceitar_da_pilha")
    assert not jogada.acao and jogada.movimentacao is None
