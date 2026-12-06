"""Testes do cofre de estados (AVL) e da sua integração com BFS e DFS (Etapa 9).

Seção 15 (estados e AVL): chave duplicada, busca existente/inexistente, mesma posição com
pistas diferentes. Fase 4 (docs/02-regras.md, seção 4.4): resultado por tipo de chave.
"""

import pytest

from urna.core.busca import BuscaEmLargura, BuscaEmProfundidade, ProblemaDoMapa
from urna.core.cofre import Classificacao, CofreDeEstados
from urna.core.estado import Estado, RegrasDeMovimento
from urna.core.mapas import AUTENTICACAO, CREDITOS_FASE3, DESTINO, ORIGEM, mapa_fase3

SEM = Estado("H", frozenset(), 2)
COM = Estado("H", frozenset({AUTENTICACAO}), 2)

# --- Classificação --------------------------------------------------------------------------


def test_estado_novo_e_inserido():
    cofre = CofreDeEstados()
    assert cofre.registrar(SEM.chave(), SEM) is Classificacao.NOVO
    assert cofre.inseridos == 1


def test_mesmo_estado_de_novo_e_repetido():
    cofre = CofreDeEstados()
    cofre.registrar(SEM.chave(), SEM)
    assert cofre.registrar(SEM.chave(), Estado("H", frozenset(), 2)) is Classificacao.REPETIDO
    assert (cofre.inseridos, cofre.repetidos, cofre.colisoes) == (1, 1, 0)


def test_estados_diferentes_com_a_mesma_chave_colidem():
    cofre = CofreDeEstados()
    cofre.registrar(SEM.chave(("posicao",)), SEM)
    assert cofre.registrar(COM.chave(("posicao",)), COM) is Classificacao.COLISAO
    assert cofre.colisoes == 1
    assert cofre.buscar(("H",)).valor == SEM  # o primeiro estado continua guardado


def test_chave_completa_separa_mesma_posicao_com_pistas_diferentes():
    cofre = CofreDeEstados()
    assert cofre.registrar(SEM.chave(), SEM) is Classificacao.NOVO
    assert cofre.registrar(COM.chave(), COM) is Classificacao.NOVO
    assert cofre.colisoes == 0


def test_consulta_existente_e_inexistente_com_caminho():
    cofre = CofreDeEstados()
    for creditos in range(6, -1, -1):
        estado = Estado("A", frozenset(), creditos)
        cofre.registrar(estado.chave(), estado)
    achou = cofre.buscar(("A", (), 3))
    assert achou.encontrado and achou.valor == Estado("A", frozenset(), 3)
    nao_achou = cofre.buscar(("A", (), 9))
    assert not nao_achou.encontrado
    assert nao_achou.caminho  # percorreu a árvore até uma folha
    assert len(nao_achou.caminho) <= cofre.altura


# --- Integração com as buscas ----------------------------------------------------------------


def explorar(busca, componentes=Estado.COMPONENTES_CHAVE):
    problema = ProblemaDoMapa(
        RegrasDeMovimento(mapa_fase3()), Estado(ORIGEM, frozenset(), CREDITOS_FASE3), DESTINO, componentes
    )
    return busca.executar(problema)


@pytest.mark.parametrize("busca", [BuscaEmLargura(), BuscaEmProfundidade()], ids=lambda b: b.nome)
def test_cofre_guarda_exatamente_os_estados_da_arvore_de_busca(busca):
    r = explorar(busca)
    assert r.cofre.inseridos == len(r.arvore)
    assert all(no.estado.chave() in r.cofre for no in r.arvore)
    assert r.altura_avl > 0 and r.rotacoes > 0


def test_bfs_registra_as_rotacoes_quando_pedido():
    r = explorar(BuscaEmLargura(registrar_eventos=True))
    assert len(r.cofre.arvore.eventos) == r.rotacoes


@pytest.mark.parametrize(
    "componentes, encontra, com_colisoes",
    [
        (("posicao",), False, True),
        (("posicao", "creditos"), False, True),
        (("posicao", "pistas"), True, True),
        (("posicao", "pistas", "creditos"), True, False),
    ],
    ids=["so-posicao", "posicao-creditos", "posicao-pistas", "completa"],
)
def test_resultado_por_tipo_de_chave_da_fase4(componentes, encontra, com_colisoes):
    r = explorar(BuscaEmLargura(), componentes)
    assert r.encontrou == encontra
    assert (r.colisoes > 0) == com_colisoes


def test_so_posicao_falha_porque_h_com_autenticacao_colide():
    """O enigma da seção 8.2: (H, {}) entra no cofre antes; (H, {aut}) colide e é descartado."""
    r = explorar(BuscaEmLargura(), ("posicao",))
    guardado = r.cofre.buscar(("H",)).valor
    assert AUTENTICACAO not in guardado.pistas
    assert all(no.estado.posicao != "H" or AUTENTICACAO not in no.estado.pistas for no in r.arvore)


def test_chave_completa_bfs_e_dfs_sem_colisoes_mas_com_repetidos():
    for busca in (BuscaEmLargura(), BuscaEmProfundidade()):
        r = explorar(busca)
        assert r.colisoes == 0
        assert r.repetidos > 0  # o mesmo estado alcançado por caminhos diferentes
