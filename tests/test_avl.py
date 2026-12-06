"""Testes da árvore AVL.

Casos da seção 15 (estados e AVL): chave duplicada, busca existente/inexistente, inserções
que provocam rotações e estados com mesma posição e pistas diferentes. Evidências da seção
8.3: sequências que provocam cada rotação, com a árvore antes e depois. Acrescentados:
invariantes (ordem, balanceamento, alturas) em inserções aleatórias e limite teórico da altura.
"""

import math
import random

import pytest

from urna.core.avl import ArvoreAVL, NoAVL

A = ArvoreAVL


def arvore_com(*chaves, registrar_eventos=False):
    arvore = ArvoreAVL(registrar_eventos=registrar_eventos)
    for chave in chaves:
        arvore.inserir(chave, f"v{chave}")
    return arvore


def verificar_invariantes(no: NoAVL | None) -> int:
    """Confere recursivamente alturas e balanceamento; devolve a altura real da subárvore."""
    if no is None:
        return 0
    he, hd = verificar_invariantes(no.esquerda), verificar_invariantes(no.direita)
    assert no.altura == 1 + max(he, hd), f"altura errada em {no.chave}"
    assert abs(he - hd) <= 1, f"nó {no.chave} desbalanceado (FB={he - hd})"
    return no.altura


# --- Árvore vazia e busca --------------------------------------------------------------------


def test_arvore_vazia():
    arvore = ArvoreAVL()
    assert len(arvore) == 0
    assert arvore.altura == 0
    resultado = arvore.buscar(10)
    assert not resultado.encontrado
    assert resultado.caminho == []
    assert arvore.instantaneo() is None


def test_busca_existente_devolve_valor_e_caminho():
    arvore = arvore_com(20, 10, 30, 5, 15)
    resultado = arvore.buscar(15)
    assert resultado.encontrado
    assert resultado.valor == "v15"
    assert resultado.caminho == [20, 10, 15]


def test_busca_inexistente_registra_caminho_ate_a_folha():
    arvore = arvore_com(20, 10, 30, 5, 15)
    resultado = arvore.buscar(12)
    assert not resultado.encontrado
    assert resultado.valor is None
    assert resultado.caminho == [20, 10, 15]
    assert 12 not in arvore


# --- Chave duplicada -----------------------------------------------------------------------


def test_chave_duplicada_nao_e_inserida_e_devolve_valor_guardado():
    arvore = ArvoreAVL()
    assert arvore.inserir(7, "original").inserido
    resultado = arvore.inserir(7, "outro")
    assert not resultado.inserido
    assert resultado.valor == "original"
    assert len(arvore) == 1
    assert arvore.buscar(7).valor == "original"


# --- As quatro rotações (seção 8.3) ---------------------------------------------------------


@pytest.mark.parametrize(
    "sequencia, tipo",
    [
        ((30, 20, 10), A.SIMPLES_DIREITA),
        ((10, 20, 30), A.SIMPLES_ESQUERDA),
        ((30, 10, 20), A.DUPLA_ESQUERDA_DIREITA),
        ((10, 30, 20), A.DUPLA_DIREITA_ESQUERDA),
    ],
)
def test_cada_sequencia_provoca_sua_rotacao(sequencia, tipo):
    arvore = arvore_com(*sequencia, registrar_eventos=True)

    # Depois da rotação, 20 é a raiz com 10 e 30 como filhos: árvore perfeitamente balanceada.
    assert arvore.raiz.chave == 20
    assert (arvore.raiz.esquerda.chave, arvore.raiz.direita.chave) == (10, 30)
    assert arvore.altura == 2
    assert arvore.rotacoes[tipo] == 1
    assert arvore.total_rotacoes == 1

    (evento,) = arvore.eventos
    assert evento.tipo == tipo
    assert evento.chave == sequencia[0]  # o nó desbalanceado é a raiz original
    assert evento.antes.altura == 3
    assert abs(evento.antes.fator_balanceamento) == 2
    assert evento.depois.chave == 20
    assert evento.depois.fator_balanceamento == 0


def test_desenho_antes_e_depois_da_rotacao():
    (evento,) = arvore_com(30, 20, 10, registrar_eventos=True).eventos
    assert evento.antes.desenhar() == "30 (h=3, FB=+2)\n    20 (h=2, FB=+1)\n        10 (h=1, FB=+0)"
    assert evento.depois.desenhar() == "    30 (h=1, FB=+0)\n20 (h=2, FB=+0)\n    10 (h=1, FB=+0)"


def test_sem_registro_de_eventos_ainda_conta_rotacoes():
    arvore = arvore_com(30, 20, 10)
    assert arvore.eventos == []
    assert arvore.total_rotacoes == 1


def test_rotacao_em_no_interno_preserva_o_resto_da_arvore():
    """Desbalanceamento abaixo da raiz: só a subárvore afetada é rotacionada."""
    arvore = arvore_com(50, 30, 70, 20, 10)
    assert arvore.raiz.chave == 50
    assert arvore.raiz.esquerda.chave == 20
    assert arvore.rotacoes[A.SIMPLES_DIREITA] == 1
    verificar_invariantes(arvore.raiz)


# --- Invariantes e complexidade ----------------------------------------------------------------


@pytest.mark.parametrize("seed", range(5))
def test_insercoes_aleatorias_mantem_invariantes(seed):
    rng = random.Random(seed)
    chaves = rng.sample(range(10_000), 1_000)
    arvore = arvore_com(*chaves)

    assert len(arvore) == 1_000
    verificar_invariantes(arvore.raiz)
    assert [c for c, _ in arvore.em_ordem()] == sorted(chaves)
    assert all(arvore.buscar(c).encontrado for c in chaves)
    # Limite teórico da AVL: altura < 1,44·log₂(n + 2).
    assert arvore.altura < 1.44 * math.log2(len(arvore) + 2)


def test_insercao_em_ordem_crescente_continua_logaritmica():
    """Pior caso de uma árvore de busca comum (viraria uma lista); a AVL fica com altura mínima."""
    arvore = arvore_com(*range(1, 1024))
    assert arvore.altura == 10  # 1023 = 2¹⁰ − 1 nós: árvore perfeita
    verificar_invariantes(arvore.raiz)


# --- Chaves de estado (enigma da seção 8.2) ----------------------------------------------------


def test_mesma_posicao_com_pistas_diferentes_sao_chaves_distintas():
    arvore = ArvoreAVL()
    sem_pista = ("H", (), 4)
    com_pista = ("H", ("autenticacao",), 2)
    assert arvore.inserir(sem_pista, "estado sem autenticação").inserido
    assert arvore.inserir(com_pista, "estado com autenticação").inserido
    assert len(arvore) == 2


def test_chave_so_com_posicao_colide():
    """Com a chave incompleta, o segundo estado encontra o primeiro: é a colisão da Fase 4."""
    arvore = ArvoreAVL()
    arvore.inserir(("H",), "estado sem autenticação")
    resultado = arvore.inserir(("H",), "estado com autenticação")
    assert not resultado.inserido
    assert resultado.valor == "estado sem autenticação"


def test_chaves_de_estado_com_creditos_de_dois_digitos_ordenam_numericamente():
    arvore = ArvoreAVL()
    for creditos in (10, 2, 9):
        arvore.inserir(("A", (), creditos))
    assert [c[2] for c, _ in arvore.em_ordem()] == [2, 9, 10]
