"""Integração manual × solver (seção 15, "Integração"; Etapa 11 do roteiro).

"Jogar uma fase manualmente e resolver a mesma fase com solver; resultados devem respeitar as
mesmas regras." O solver não tem regras próprias: ele usa ``RegrasDeMovimento``, a mesma classe
do modo manual — os testes abaixo demonstram isso por consequência, não por inspeção.
"""

from dataclasses import replace

import pytest

from urna.core.estado import RegrasDeMovimento
from urna.core.mapas import DESTINO
from urna.game.fase3 import Fase3
from urna.game.jogo import Jogo
from urna.game.solver import Cenario, Solver


def jogar_fase3(caminho):
    fase = Fase3()
    jogadas = [fase.mover(destino) for destino in caminho[1:]]
    return fase, jogadas


def test_rota_do_solver_conquista_o_selo_no_modo_manual():
    comparacao = Solver().resolver(Cenario.mapa_da_fase3())
    for busca in comparacao.resultados:
        fase, jogadas = jogar_fase3(["A", *busca.acoes])
        assert all(j.acao.ok for j in jogadas)
        assert fase.selo
        assert fase.navegacao.creditos_gastos == busca.custo


@pytest.mark.parametrize(
    "caminho",
    [["A", "B", "H", "D", "H", "F"], ["A", "C", "H", "D", "H", "F"], ["A", "C", "E", "G", "D", "H", "F"]],
)
def test_rota_manual_e_validada_pelo_solver_e_nunca_mais_curta_que_a_bfs(caminho):
    fase, _ = jogar_fase3(caminho)
    assert fase.selo
    cenario = Cenario.mapa_da_fase3()
    assert Solver.validar_rota(cenario, fase.navegacao.caminho).ok
    assert fase.navegacao.creditos_gastos >= Solver().resolver(cenario).bfs.custo


@pytest.mark.parametrize("caminho", [["A", "B", "H", "F"], ["A", "B", "H", "D", "G"]], ids=["T1", "T2"])
def test_recusa_manual_e_do_solver_tem_a_mesma_mensagem(caminho):
    _, jogadas = jogar_fase3(caminho)
    recusa_manual = jogadas[-1].acao.mensagem
    recusa_solver = Solver.validar_rota(Cenario.mapa_da_fase3(), caminho).mensagem
    assert not jogadas[-1].acao.ok
    assert recusa_manual in recusa_solver


def test_solver_chama_as_regras_do_modo_manual(monkeypatch):
    """Se as regras de movimento recusarem tudo, o solver também não acha rota: não há caminho
    paralelo que ignore as regras."""
    monkeypatch.setattr(RegrasDeMovimento, "sucessores", lambda self, estado: [])
    comparacao = Solver().resolver(Cenario.mapa_da_fase3())
    assert not any(r.encontrou for r in comparacao.resultados)


def test_solver_explora_estados_em_vez_de_resposta_fixa():
    """Mudando as condições do mapa, a resposta muda: sem a porta em F, o atalho passa a valer."""
    cenario = Cenario.mapa_da_fase3()
    cenario.grafo.definir_exigencia(DESTINO, frozenset())
    assert Solver().resolver(cenario).bfs.acoes == ["B", "H", "F"]
    com_poucos_creditos = replace(Cenario.mapa_da_fase3(), inicial=replace(cenario.inicial, creditos=4))
    assert not Solver().resolver(com_poucos_creditos).bfs.encontrou


def test_roteiro_da_demonstracao_do_readme_conquista_os_cinco_selos():
    """As jogadas exatas do "Roteiro da demonstração em sala" (README) valem para os dados padrão."""
    jogo = Jogo(codinome="Demonstração")
    assert jogo.fase_atual.ordenar(("zona", "secao", "timestamp"), "merge").acao.ok
    jogo.avancar()
    for acao in ["guardar_na_pilha", "aceitar_da_fila", "quarentena_da_fila", "aceitar_da_fila",
                 "aceitar_da_pilha", "quarentena_da_fila", "aceitar_da_fila"]:
        assert jogo.fase_atual.executar(acao).acao.ok
    jogo.avancar()
    for destino in ["B", "H", "D", "H", "F"]:
        assert jogo.fase_atual.mover(destino).acao.ok
    jogo.avancar()
    fase4 = jogo.fase_atual
    fase4.explorar(("posicao", "pistas", "creditos"))
    fase4.executar_tudo()
    assert fase4.consultar("A", frozenset(), 6).encontrado
    assert not fase4.consultar("F", frozenset(), 6).encontrado
    jogo.avancar()
    fase5 = jogo.fase_atual
    assert fase5.escolher_zona(2).ok
    assert fase5.ordenar(("zona", "secao", "timestamp"), "merge").acao.ok
    for acao in ["aceitar_da_fila", "quarentena_da_fila", "aceitar_da_fila", "aceitar_da_fila"]:
        assert fase5.triar(acao).acao.ok
    for destino in ["RO", "S1", "RO", "H", "RL", "F"]:
        assert fase5.mover(destino).acao.ok
    assert len(jogo.selos) == 5 and jogo.cofre_aberto
