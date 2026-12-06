"""Testes do grafo e dos mapas.

Seção 15 (grafo): vértice isolado, ciclos, caminhos alternativos e vizinhos repetidos (o destino
inalcançável é testado com a busca, na Etapa 8). Seção 7.1: mínimo de 8 vértices e 10 arestas,
com bifurcações e pelo menos um ciclo.
"""

import pytest

from urna.core.grafo import Grafo, GrafoInvalidoError, Vertice
from urna.core.mapas import AUTENTICACAO, SEQUENCIA, laudo, mapa_fase3, mapa_fase5


def grafo_com(*ids, canais=()):
    grafo = Grafo()
    for id_vertice in ids:
        grafo.adicionar_vertice(Vertice(id_vertice, f"Sistema {id_vertice}"))
    for origem, destino in canais:
        grafo.conectar(origem, destino)
    return grafo


# --- Montagem e validações ----------------------------------------------------------------


def test_canal_vale_nos_dois_sentidos():
    grafo = grafo_com("A", "B", canais=[("A", "B")])
    assert grafo.vizinhos("A") == ["B"]
    assert grafo.vizinhos("B") == ["A"]
    assert grafo.num_canais == 1


def test_vizinhos_em_ordem_alfabetica_independente_da_ordem_de_insercao():
    grafo = grafo_com("A", "B", "C", "D", canais=[("A", "D"), ("A", "B"), ("C", "A")])
    assert grafo.vizinhos("A") == ["B", "C", "D"]


def test_vizinhos_repetidos_sao_recusados():
    grafo = grafo_com("A", "B", canais=[("A", "B")])
    with pytest.raises(GrafoInvalidoError, match="repetido"):
        grafo.conectar("B", "A")  # o mesmo canal, no sentido inverso
    assert grafo.vizinhos("A") == ["B"]


@pytest.mark.parametrize(
    "origem, destino, erro",
    [("A", "Z", "inexistente"), ("A", "A", "si mesmo")],
)
def test_canais_invalidos(origem, destino, erro):
    with pytest.raises(GrafoInvalidoError, match=erro):
        grafo_com("A", "B").conectar(origem, destino)


def test_vertice_repetido():
    with pytest.raises(GrafoInvalidoError):
        grafo_com("A", "A")


def test_consulta_a_vertice_inexistente():
    with pytest.raises(GrafoInvalidoError):
        grafo_com("A").vizinhos("Z")


def test_vertice_isolado_e_permitido():
    grafo = grafo_com("A", "B", "X", canais=[("A", "B")])
    assert grafo.vizinhos("X") == []
    assert "X" in grafo


def test_definir_exigencia_troca_a_porta():
    grafo = grafo_com("A", "F", canais=[("A", "F")])
    grafo.definir_exigencia("F", frozenset({"laudo_2"}))
    assert grafo.vertice("F").exige == {"laudo_2"}


# --- Mapa da Fase 3 (cenário 1) ------------------------------------------------------------


def test_mapa_fase3_atende_ao_minimo_da_secao_7_1():
    grafo = mapa_fase3()
    assert grafo.num_vertices == 8
    assert grafo.num_canais == 10


def test_mapa_fase3_bifurcacoes():
    grafo = mapa_fase3()
    assert grafo.vizinhos("A") == ["B", "C"]
    assert grafo.vizinhos("C") == ["A", "B", "E", "H"]
    assert grafo.vizinhos("H") == ["B", "C", "D", "F"]


def test_mapa_fase3_d_e_beco_sem_ligacao_direta_com_f():
    grafo = mapa_fase3()
    assert grafo.vizinhos("D") == ["G", "H"]
    assert not grafo.tem_canal("D", "F")


@pytest.mark.parametrize("ciclo", [("A", "B", "C"), ("B", "C", "H"), ("C", "H", "D", "G", "E")])
def test_mapa_fase3_ciclos(ciclo):
    grafo = mapa_fase3()
    for atual, proximo in zip(ciclo, ciclo[1:] + ciclo[:1]):
        assert grafo.tem_canal(atual, proximo)


def test_mapa_fase3_pistas_e_portas():
    grafo = mapa_fase3()
    assert grafo.vertice("D").pista == AUTENTICACAO
    assert grafo.vertice("E").pista == SEQUENCIA
    assert grafo.vertice("F").exige == {AUTENTICACAO}
    assert grafo.vertice("G").exige == {SEQUENCIA}


# --- Mapa da Fase 5 (cenário 2) ------------------------------------------------------------


def test_mapa_fase5_tamanho_e_laudos():
    grafo = mapa_fase5({1, 3})
    assert (grafo.num_vertices, grafo.num_canais) == (12, 16)
    assert grafo.vertice("F").exige == {laudo(1), laudo(3)}
    assert [grafo.vertice(f"S{s}").pista for s in (1, 2, 3, 4)] == [laudo(s) for s in (1, 2, 3, 4)]


@pytest.mark.parametrize("secoes", [set(), {5}, {0, 1}])
def test_mapa_fase5_secoes_invalidas(secoes):
    with pytest.raises(ValueError):
        mapa_fase5(secoes)
