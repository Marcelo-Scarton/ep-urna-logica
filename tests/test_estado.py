"""Testes de estado, chave canônica e regras de movimento.

Seção 15 (estados): mesma posição com pistas diferentes. Seção 7.5: cenários T1–T5
(docs/02-regras.md, seção 3.5) e as rotas válidas do cenário 2.
"""

import pytest

from urna.core.estado import Estado, RegrasDeMovimento
from urna.core.mapas import (
    AUTENTICACAO,
    CREDITOS_FASE3,
    DESTINO,
    ORIGEM,
    SEQUENCIA,
    laudo,
    mapa_fase3,
    mapa_fase5,
)


@pytest.fixture
def regras():
    return RegrasDeMovimento(mapa_fase3())


@pytest.fixture
def inicio():
    return Estado(ORIGEM, frozenset(), CREDITOS_FASE3)


# --- Estado e chave --------------------------------------------------------------------------


def test_estado_e_imutavel():
    estado = Estado("A", frozenset(), 6)
    with pytest.raises(AttributeError):
        estado.posicao = "B"


def test_mesma_posicao_com_pistas_diferentes_sao_estados_diferentes():
    sem = Estado("H", frozenset(), 4)
    com = Estado("H", frozenset({AUTENTICACAO}), 4)
    assert sem != com
    assert sem.chave() != com.chave()
    assert sem.chave(("posicao",)) == com.chave(("posicao",))  # a colisão da Fase 4


def test_chave_canonica_independe_da_ordem_das_pistas():
    a = Estado("H", frozenset([AUTENTICACAO, SEQUENCIA]), 2)
    b = Estado("H", frozenset([SEQUENCIA, AUTENTICACAO]), 2)
    assert a.chave() == b.chave() == ("H", (AUTENTICACAO, SEQUENCIA), 2)


def test_chave_com_componentes_escolhidos():
    estado = Estado("H", frozenset({AUTENTICACAO}), 2)
    assert estado.chave(("posicao", "pistas")) == ("H", (AUTENTICACAO,))
    assert estado.chave(("creditos", "posicao")) == (2, "H")


@pytest.mark.parametrize("componentes", [(), ("energia",)])
def test_chave_com_componentes_invalidos(componentes):
    with pytest.raises(ValueError):
        Estado("A").chave(componentes)


def test_portas_liberadas_sao_derivadas_das_pistas():
    grafo = mapa_fase3()
    assert Estado("A").portas_liberadas(grafo) == frozenset()
    assert Estado("D", frozenset({AUTENTICACAO})).portas_liberadas(grafo) == {"F"}
    assert Estado("G", frozenset({AUTENTICACAO, SEQUENCIA})).portas_liberadas(grafo) == {"F", "G"}


# --- Movimento: aceito e recusado ----------------------------------------------------------


def test_movimento_valido_consome_credito(regras, inicio):
    movimento = regras.mover(inicio, "B")
    assert movimento.ok
    assert movimento.estado == Estado("B", frozenset(), 5)
    assert movimento.pista_coletada is None


def test_entrar_no_vertice_com_pista_a_coleta(regras):
    movimento = regras.mover(Estado("H", frozenset(), 3), "D")
    assert movimento.pista_coletada == AUTENTICACAO
    assert movimento.estado.pistas == {AUTENTICACAO}
    assert "credencial de autenticação" in movimento.resultado.mensagem


def test_pista_ja_coletada_nao_e_coletada_de_novo(regras):
    movimento = regras.mover(Estado("H", frozenset({AUTENTICACAO}), 3), "D")
    assert movimento.ok and movimento.pista_coletada is None


@pytest.mark.parametrize(
    "estado, destino, regra, trecho",
    [
        (Estado("B", frozenset(), 5), "E", "M1", "Não há canal entre Arquivo Norte e Unidade Oeste"),
        (Estado("H", frozenset(), 4), "F", "M2", "Centro de Validação exige a credencial de autenticação"),
        (Estado("H", frozenset({AUTENTICACAO}), 0), "F", "M3", "o trajeto custa 1, restam 0"),
    ],
)
def test_recusas_nao_alteram_o_estado(regras, estado, destino, regra, trecho):
    movimento = regras.mover(estado, destino)
    assert not movimento.ok
    assert movimento.regra == regra
    assert trecho in movimento.resultado.mensagem
    assert movimento.estado is estado


def test_ordem_das_verificacoes_porta_antes_de_creditos(regras):
    """Sem autenticação e sem créditos: a recusa informada é a da porta (M2)."""
    assert regras.mover(Estado("H", frozenset(), 0), "F").regra == "M2"


# --- Sucessores ------------------------------------------------------------------------------


def test_sucessores_em_ordem_alfabetica_e_so_validos(regras):
    sem_autenticacao = regras.sucessores(Estado("H", frozenset(), 4))
    assert [d for d, _ in sem_autenticacao] == ["B", "C", "D"]  # F barrado pela porta
    com_autenticacao = regras.sucessores(Estado("H", frozenset({AUTENTICACAO}), 2))
    assert [d for d, _ in com_autenticacao] == ["B", "C", "D", "F"]


def test_sem_creditos_nao_ha_sucessores(regras):
    assert regras.sucessores(Estado("H", frozenset({AUTENTICACAO}), 0)) == []


# --- Cenários T1–T5 (seção 7.5) ----------------------------------------------------------------


@pytest.mark.parametrize(
    "nome, caminho, recusado_em, regra",
    [
        ("T1 mais curto sem autenticação", ["B", "H", "F"], "F", "M2"),
        ("T2 Arquivo Oeste sem sequência", ["B", "H", "D", "G"], "G", "M2"),
        ("T3 créditos insuficientes", ["B", "C", "E", "G", "D", "H", "F"], "F", "M3"),
    ],
)
def test_caminhos_que_violam_as_regras_sao_recusados(regras, inicio, nome, caminho, recusado_em, regra):
    final, recusa = regras.percorrer(inicio, caminho)
    assert recusa is not None, nome
    assert recusa.regra == regra
    assert final.posicao == caminho[caminho.index(recusado_em) - 1]


@pytest.mark.parametrize(
    "nome, caminho, custo",
    [
        ("T4 rota leste pelo norte", ["B", "H", "D", "H", "F"], 5),
        ("T4' rota leste pelo sul", ["C", "H", "D", "H", "F"], 5),
        ("T5 rota oeste", ["C", "E", "G", "D", "H", "F"], 6),
    ],
)
def test_rotas_validas_sao_aceitas(regras, inicio, nome, caminho, custo):
    final, recusa = regras.percorrer(inicio, caminho)
    assert recusa is None, nome
    assert final.posicao == DESTINO
    assert CREDITOS_FASE3 - final.creditos == custo


# --- Cenário 2 (Fase 5) ------------------------------------------------------------------------


def test_fase5_atalho_sempre_invalido():
    regras = RegrasDeMovimento(mapa_fase5({2}))
    _, recusa = regras.percorrer(Estado(ORIGEM, frozenset(), 20), ["RO", "H", "RL", "F"])
    assert recusa.regra == "M2"
    assert "laudo da Seção 2" in recusa.resultado.mensagem


@pytest.mark.parametrize(
    "caminho",
    [
        ["RO", "S1", "RO", "S3", "RS", "H", "RL", "F"],
        ["B", "S3", "RO", "S1", "RN", "H", "RL", "F"],
    ],
)
def test_fase5_rotas_do_exemplo_com_secoes_1_e_3(caminho):
    regras = RegrasDeMovimento(mapa_fase5({1, 3}))
    final, recusa = regras.percorrer(Estado(ORIGEM, frozenset(), 8), caminho)
    assert recusa is None
    assert final.posicao == DESTINO and final.creditos == 0
    assert {laudo(1), laudo(3)} <= final.pistas
