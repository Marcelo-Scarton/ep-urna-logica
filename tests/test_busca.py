"""Testes de BFS e DFS.

Seção 15 (BFS/DFS): grafo pequeno com ordem de visita conhecida; caminho e estados visitados.
Seção 15 (grafo): destino inalcançável, ciclos e caminhos alternativos. Depois, integração com
o mapa do jogo (cenários 1 e 2).

Grafo pequeno usado (vizinhos em ordem alfabética)::

    A ─ B ─ D ─ F
    │   │   │
    C ──┘   E        X (isolado)

    A: B, C   B: A, C, D   C: A, B   D: B, E, F   E: D   F: D
"""

import pytest

from urna.core.busca import (
    BuscaAEstrela,
    BuscaEmLargura,
    BuscaEmProfundidade,
    NoDeBusca,
    ProblemaDoMapa,
    ProblemaNoGrafo,
)
from urna.core.estado import Estado, RegrasDeMovimento
from urna.core.grafo import Grafo, Vertice
from urna.core.mapas import AUTENTICACAO, CREDITOS_FASE3, DESTINO, ORIGEM, laudo, mapa_fase3, mapa_fase5

BUSCAS = [BuscaEmLargura(), BuscaEmProfundidade(), BuscaAEstrela()]


@pytest.fixture
def pequeno():
    grafo = Grafo()
    for id_vertice in "ABCDEFX":
        grafo.adicionar_vertice(Vertice(id_vertice, id_vertice))
    for origem, destino in [("A", "B"), ("A", "C"), ("B", "C"), ("B", "D"), ("D", "E"), ("D", "F")]:
        grafo.conectar(origem, destino)
    return grafo


# --- Grafo pequeno: ordem de visita conhecida ---------------------------------------------------


def test_bfs_ordem_de_visita_em_niveis(pequeno):
    r = BuscaEmLargura().executar(ProblemaNoGrafo(pequeno, "A"))
    assert r.ordem_visita == ["A", "B", "C", "D", "E", "F"]  # nível 0 | 1 | 2 | 3
    assert not r.encontrou  # sem destino: percorre tudo


def test_dfs_ordem_de_visita_em_profundidade(pequeno):
    r = BuscaEmProfundidade().executar(ProblemaNoGrafo(pequeno, "A"))
    assert r.ordem_visita == ["A", "B", "C", "D", "E", "F"]
    profundidades = {no.estado: no.profundidade for no in r.arvore}
    assert profundidades == {"A": 0, "B": 1, "C": 2, "D": 2, "E": 3, "F": 3}


def test_bfs_e_dfs_diferem_quando_ha_ramos(pequeno):
    """A partir de D: BFS visita os vizinhos de D antes de seguir; DFS desce até o fim de B."""
    bfs = BuscaEmLargura().executar(ProblemaNoGrafo(pequeno, "D"))
    dfs = BuscaEmProfundidade().executar(ProblemaNoGrafo(pequeno, "D"))
    assert bfs.ordem_visita == ["D", "B", "E", "F", "A", "C"]
    assert dfs.ordem_visita == ["D", "B", "A", "C", "E", "F"]


def test_bfs_caminho_com_menos_arestas(pequeno):
    r = BuscaEmLargura().executar(ProblemaNoGrafo(pequeno, "C", "F"))
    assert r.encontrou
    assert [e for _, e in r.caminho] == ["C", "B", "D", "F"]
    assert r.custo == 3


def test_dfs_pode_achar_caminho_mais_longo(pequeno):
    """De C para D: DFS vai por A antes de testar B diretamente."""
    dfs = BuscaEmProfundidade().executar(ProblemaNoGrafo(pequeno, "C", "D"))
    bfs = BuscaEmLargura().executar(ProblemaNoGrafo(pequeno, "C", "D"))
    assert [e for _, e in dfs.caminho] == ["C", "A", "B", "D"]
    assert [e for _, e in bfs.caminho] == ["C", "B", "D"]


@pytest.mark.parametrize("busca", BUSCAS, ids=lambda b: b.nome)
def test_destino_inalcancavel(pequeno, busca):
    r = busca.executar(ProblemaNoGrafo(pequeno, "A", "X"))
    assert not r.encontrou
    assert r.caminho == [] and r.custo is None
    assert sorted(r.ordem_visita) == ["A", "B", "C", "D", "E", "F"]  # explorou todo o alcançável


@pytest.mark.parametrize("busca", BUSCAS, ids=lambda b: b.nome)
def test_origem_isolada(pequeno, busca):
    r = busca.executar(ProblemaNoGrafo(pequeno, "X", "A"))
    assert not r.encontrou and r.ordem_visita == ["X"]


@pytest.mark.parametrize("busca", BUSCAS, ids=lambda b: b.nome)
def test_origem_igual_ao_destino(pequeno, busca):
    r = busca.executar(ProblemaNoGrafo(pequeno, "A", "A"))
    assert r.encontrou and r.custo == 0 and r.acoes == []


@pytest.mark.parametrize("busca", BUSCAS, ids=lambda b: b.nome)
def test_ciclos_nao_geram_visitas_repetidas(pequeno, busca):
    r = busca.executar(ProblemaNoGrafo(pequeno, "A"))
    assert len(r.ordem_visita) == len(set(r.ordem_visita)) == 6
    assert len(r.arvore) == 6


def test_metricas_de_fronteira(pequeno):
    bfs = BuscaEmLargura().executar(ProblemaNoGrafo(pequeno, "A"))
    dfs = BuscaEmProfundidade().executar(ProblemaNoGrafo(pequeno, "A"))
    assert bfs.max_fronteira == 2  # ex.: fila [B, C] ou [E, F]
    assert dfs.max_fronteira == 3  # profundidade de E e F
    assert bfs.tempo_ms >= 0 and dfs.tempo_ms >= 0


def test_arvore_de_busca_reconstroi_caminho():
    raiz = NoDeBusca("A")
    folha = raiz.filho("B", "B").filho("D", "D")
    assert folha.caminho() == [(None, "A"), ("B", "B"), ("D", "D")]
    assert folha.profundidade == 2


# --- Mapa do jogo: cenário 1 (Fase 3) ---------------------------------------------------------------


def problema_fase3(creditos=CREDITOS_FASE3):
    return ProblemaDoMapa(RegrasDeMovimento(mapa_fase3()), Estado(ORIGEM, frozenset(), creditos), DESTINO)


def test_bfs_no_mapa_encontra_a_rota_leste_mais_curta_valida():
    r = BuscaEmLargura().executar(problema_fase3())
    assert r.encontrou
    assert r.acoes == ["B", "H", "D", "H", "F"]  # alfabética entre as duas de custo 5
    assert r.custo == 5
    assert AUTENTICACAO in r.caminho[-1][1].pistas


def test_bfs_nunca_toma_o_atalho_invalido():
    r = BuscaEmLargura().executar(problema_fase3())
    assert r.acoes != ["B", "H", "F"]


def test_dfs_no_mapa_encontra_rota_valida():
    regras = RegrasDeMovimento(mapa_fase3())
    r = BuscaEmProfundidade().executar(problema_fase3())
    assert r.encontrou
    final, recusa = regras.percorrer(Estado(ORIGEM, frozenset(), CREDITOS_FASE3), r.acoes)
    assert recusa is None and final.posicao == DESTINO  # a rota do solver passa pelas regras manuais


@pytest.mark.parametrize("busca", BUSCAS, ids=lambda b: b.nome)
def test_mapa_visita_h_com_e_sem_autenticacao(busca):
    """Posição igual não é estado igual: H aparece como estados distintos na exploração."""
    r = busca.executar(problema_fase3())
    em_h = {e for e in r.ordem_visita if e.posicao == "H"}
    assert any(AUTENTICACAO in e.pistas for e in em_h)
    assert any(AUTENTICACAO not in e.pistas for e in em_h)


@pytest.mark.parametrize("busca", BUSCAS, ids=lambda b: b.nome)
def test_sem_creditos_suficientes_nao_ha_rota(busca):
    r = busca.executar(problema_fase3(creditos=4))
    assert not r.encontrou


@pytest.mark.parametrize("busca", BUSCAS, ids=lambda b: b.nome)
def test_estados_explorados_sao_distintos(busca):
    r = busca.executar(problema_fase3())
    chaves = [e.chave() for e in r.ordem_visita]
    assert len(chaves) == len(set(chaves))


# --- Mapa do jogo: cenário 2 (Fase 5) ----------------------------------------------------------------


@pytest.mark.parametrize(
    "secoes, custo_minimo",
    [({1}, 6), ({2}, 6), ({1, 3}, 8), ({1, 2, 3, 4}, 10)],
)
def test_bfs_calcula_custo_minimo_da_fase5(secoes, custo_minimo):
    """Base para os créditos da Fase 5 (custo mínimo + 2)."""
    problema = ProblemaDoMapa(RegrasDeMovimento(mapa_fase5(secoes)), Estado(ORIGEM, frozenset(), 30), DESTINO)
    r = BuscaEmLargura().executar(problema)
    assert r.custo == custo_minimo
    assert {laudo(s) for s in secoes} <= r.caminho[-1][1].pistas


def test_dfs_na_fase5_respeita_as_regras_e_nao_e_mais_curta_que_a_bfs():
    regras = RegrasDeMovimento(mapa_fase5({1, 3}))
    inicio = Estado(ORIGEM, frozenset(), 10)
    bfs = BuscaEmLargura().executar(ProblemaDoMapa(regras, inicio, DESTINO))
    dfs = BuscaEmProfundidade().executar(ProblemaDoMapa(regras, inicio, DESTINO))
    assert dfs.encontrou
    assert dfs.custo >= bfs.custo
    assert regras.percorrer(inicio, dfs.acoes)[1] is None


def test_dfs_com_muitos_creditos_vagueia_e_bfs_nao():
    """Com créditos de sobra, a DFS aceita o primeiro caminho que funciona, por mais longo que
    seja; a BFS continua com o mínimo. Por isso a Fase 5 dá só o mínimo + 2 de folga."""
    problema = ProblemaDoMapa(RegrasDeMovimento(mapa_fase5({1})), Estado(ORIGEM, frozenset(), 30), DESTINO)
    assert BuscaEmLargura().executar(problema).custo == 6
    assert BuscaEmProfundidade().executar(problema).custo > 6


# --- A* (bônus da seção 18): heurística comparada com BFS/DFS ------------------------------------

CENARIOS_DO_MAPA = [(), (1,), (2,), (1, 4), (1, 3, 4), (1, 2, 3, 4)]


@pytest.mark.parametrize("secoes", CENARIOS_DO_MAPA, ids=str)
def test_a_estrela_acha_o_custo_minimo_da_bfs_explorando_menos(secoes):
    from urna.game.solver import Cenario, Solver

    cenario = Cenario.pelas_secoes(secoes)
    bfs = BuscaEmLargura().executar(cenario.problema())
    aestrela = BuscaAEstrela().executar(cenario.problema())
    assert aestrela.encontrou and aestrela.custo == bfs.custo
    assert aestrela.estados_explorados < bfs.estados_explorados
    assert Solver.validar_rota(cenario, ["A", *aestrela.acoes]).ok


@pytest.mark.parametrize("secoes", CENARIOS_DO_MAPA, ids=str)
def test_estimativa_nunca_supera_o_custo_real(secoes):
    """Heurística admissível: para cada estado que a BFS descobre, a estimativa não passa do custo
    real até o destino (calculado por outra BFS a partir dele; sem rota, qualquer valor serve)."""
    from urna.game.solver import Cenario

    cenario = Cenario.pelas_secoes(secoes)
    problema = cenario.problema()
    for no in BuscaEmLargura().executar(problema).arvore:
        real = BuscaEmLargura().executar(ProblemaDoMapa(problema.regras, no.estado, DESTINO))
        if real.encontrou:
            assert problema.estimativa(no.estado) <= real.custo


def test_estimativa_conta_os_laudos_pendentes():
    regras = RegrasDeMovimento(mapa_fase5([1]))
    problema = ProblemaDoMapa(regras, Estado(ORIGEM, frozenset(), 10), DESTINO)
    sem_laudo = problema.estimativa(Estado("RL", frozenset(), 5))
    com_laudo = problema.estimativa(Estado("RL", frozenset({laudo(1)}), 5))
    assert com_laudo == 1  # RL é vizinho de F
    assert sem_laudo == 3 + 4  # RL → S1 (3 canais) e S1 → F (4 canais)
    assert problema.estimativa(Estado(DESTINO, frozenset({laudo(1)}), 5)) == 0


def test_sem_estimativa_o_a_estrela_acha_caminho_minimo_no_grafo(pequeno):
    r = BuscaAEstrela().executar(ProblemaNoGrafo(pequeno, "A", "F"))
    assert r.custo == BuscaEmLargura().executar(ProblemaNoGrafo(pequeno, "A", "F")).custo
