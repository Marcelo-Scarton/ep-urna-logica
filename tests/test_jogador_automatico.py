"""Modo automático: a ÍRIS joga a partida inteira por busca, pelas mesmas regras do modo manual."""

from dataclasses import replace

import pytest

from urna.core.busca import BuscaEmLargura
from urna.core.gerador import GeradorDeLotes
from urna.game.fase2 import evidencias_da_fase2
from urna.game.jogador_automatico import (
    JogadorAutomatico,
    ProblemaDaOrdenacao,
    ProblemaDaTriagem,
)
from urna.game.jogo import Jogo
from urna.game.organizacao import OrganizadorDeLote
from urna.game.triagem import RegrasDeCustodia, Triagem


@pytest.mark.parametrize("seed", [Jogo.SEED_MINIMA, 7, Jogo.SEED_PADRAO, 1234, Jogo.SEED_MAXIMA])
def test_conquista_os_cinco_selos(seed):
    partida = JogadorAutomatico().jogar(seed)
    assert partida.concluida
    assert [f.selo for f in partida.fases] == [True] * 5
    assert partida.jogo.fase5.relatorio.consistente
    assert partida.zona == JogadorAutomatico.zona_da_seed(seed)


def test_zona_sai_da_seed():
    assert {JogadorAutomatico.zona_da_seed(s) for s in range(10)} == set(range(1, GeradorDeLotes.ZONAS + 1))


def test_cada_fase_registra_acoes_e_buscas():
    partida = JogadorAutomatico().jogar(Jogo.SEED_PADRAO)
    for fase in partida.fases:
        assert fase.acoes and fase.buscas and fase.estados_explorados > 0
    assert [c.cenario.nome.split(" (")[0] for c in partida.comparacoes] == ["Cenário 1", "Cenário 2"]


def test_ordenacao_encontrada_e_aprovada_pela_auditoria():
    gerador = GeradorDeLotes(Jogo.SEED_PADRAO)
    organizador = OrganizadorDeLote(gerador.embaralhar(gerador.gerar(15)))
    busca = BuscaEmLargura().executar(ProblemaDaOrdenacao(organizador))
    assert busca.encontrou and len(busca.acoes) == 1  # BFS: menor número de ordenações
    for criterio, algoritmo in busca.acoes:
        jogada = organizador.ordenar(criterio, algoritmo)
    assert jogada.aprovada
    assert organizador.lista != organizador.lote_original  # a busca trabalhou em cópias


def test_triagem_segue_as_regras_e_nao_uma_sequencia_fixa():
    invertidas = [replace(e, assinatura_valida=not e.assinatura_valida) for e in evidencias_da_fase2()]
    for evidencias in (evidencias_da_fase2(), invertidas):
        triagem = Triagem(evidencias)
        busca = BuscaEmLargura().executar(ProblemaDaTriagem(triagem))
        assert busca.encontrou
        for acao in busca.acoes:
            assert getattr(triagem, acao)().acao
        assert triagem.concluida
        esperada = [e.id_evidencia for e in RegrasDeCustodia.sequencia_esperada(evidencias)]
        assert [e.id_evidencia for e in triagem.custodia] == esperada


def test_sem_regra_que_aceite_a_custodia_para_na_fase2(monkeypatch):
    from urna.core.resultado import ResultadoAcao

    monkeypatch.setattr(RegrasDeCustodia, "pode_entrar_na_custodia",
                        staticmethod(lambda evidencia, custodia: ResultadoAcao.recusado("bloqueado")))
    partida = JogadorAutomatico().jogar(Jogo.SEED_PADRAO)
    assert not partida.concluida
    assert [f.selo for f in partida.fases] == [True, False]
    assert partida.jogo.numero_fase_atual == 2


def test_fase4_escolhe_a_menor_chave_sem_colisoes_e_consulta_o_cofre():
    partida = JogadorAutomatico().jogar(Jogo.SEED_PADRAO)
    fase4 = partida.jogo.fase4
    assert fase4.componentes == ("posicao", "pistas", "creditos")
    assert fase4.consultou_existente and fase4.consultou_inexistente
