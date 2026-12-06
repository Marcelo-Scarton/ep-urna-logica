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


# --- Cofre passo a passo e objetivo (exibição) ------------------------------------------------


def test_cofre_no_passo_reconstitui_a_arvore_final():
    fase = explorada()
    assert fase.cofre_no_passo().arvore == fase.exploracao.cofre.arvore.instantaneo()


def test_cofre_antes_do_primeiro_passo_tem_so_o_estado_inicial():
    fase = Fase4()
    fase.explorar(COMPLETA)
    cofre = fase.cofre_no_passo()
    assert cofre.arvore.chave == fase.inicial.chave(COMPLETA)
    assert cofre.arvore.esquerda is None and cofre.arvore.direita is None
    assert cofre.respostas == {} and cofre.rotacoes == []


def test_cofre_no_passo_cresce_e_mostra_as_respostas_do_ultimo_passo():
    fase = Fase4()
    fase.explorar(("posicao",))
    tamanhos, colisoes = [], 0
    while not fase.terminou:
        passo = fase.proximo_passo()
        cofre = fase.cofre_no_passo()
        primeira_resposta = {}
        for g in passo.gerados:
            primeira_resposta.setdefault(g.chave, g.classificacao)
        assert cofre.respostas == primeira_resposta
        colisoes += list(cofre.respostas.values()).count(Classificacao.COLISAO)
        tamanhos.append(_tamanho(cofre.arvore))
    assert tamanhos == sorted(tamanhos)  # o cofre nunca perde estados
    assert colisoes > 0  # só a posição: as colisões aparecem na árvore


def test_rotacoes_por_passo_somam_o_total():
    fase = Fase4()
    fase.explorar(COMPLETA)
    total = 0
    while not fase.terminou:
        fase.proximo_passo()
        total += len(fase.cofre_no_passo().rotacoes)
    assert total == fase.exploracao.rotacoes


def test_objetivos_marcados_conforme_o_jogador_cumpre():
    fase = Fase4()
    assert [feito for _, feito in fase.objetivos] == [False, False]
    fase = explorada()
    assert [feito for _, feito in fase.objetivos] == [True, False]
    fase.consultar("H", frozenset({AUTENTICACAO}), 2)
    fase.consultar("F", frozenset(), 6)
    assert [feito for _, feito in fase.objetivos] == [True, True]


def _tamanho(no):
    return 0 if no is None else 1 + _tamanho(no.esquerda) + _tamanho(no.direita)


# --- Prévia da chave (comparador) -----------------------------------------------------------------


def test_situacoes_parecidas_sao_visitadas_de_fato():
    fase = explorada()
    for a, b, _ in Fase4.SITUACOES_PARECIDAS:
        for estado in (a, b):
            assert estado.chave(COMPLETA) in fase.exploracao.cofre


@pytest.mark.parametrize(
    "componentes, iguais",
    [
        (("posicao",), [True, True]),
        (("posicao", "creditos"), [True, False]),  # sem pistas: o enigma 8.2 se confunde
        (("posicao", "pistas"), [False, True]),  # sem créditos: colisões "por sorte"
        (COMPLETA, [False, False]),
        (("posicao", "portas", "creditos"), [False, False]),  # portas equivalem às pistas aqui
    ],
)
def test_comparador_mostra_quais_situacoes_se_confundem(componentes, iguais):
    assert [c.mesma_chave for c in Fase4().comparar(componentes)] == iguais


def test_comparador_concorda_com_a_exploracao():
    """Chave sem nenhum par confundido ⇔ exploração sem colisões (para as chaves do jogo)."""
    for componentes in (("posicao",), ("posicao", "creditos"), ("posicao", "pistas"), COMPLETA):
        fase = explorada(componentes)
        sem_confusao = not any(c.mesma_chave for c in fase.comparar(componentes))
        assert sem_confusao == (fase.exploracao.colisoes == 0)


def test_comparador_recusa_chave_invalida_e_nao_altera_a_fase():
    fase = Fase4()
    assert not fase.comparar(()).ok
    assert fase.componentes is None and fase.exploracao is None
