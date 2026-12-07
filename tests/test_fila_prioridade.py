"""Fila de prioridade (heap mínimo), bônus da seção 18: casos mínimos da seção 15 e ordem de saída."""

import random

import pytest

from urna.core.fila_prioridade import FilaDePrioridade
from urna.core.no import EstruturaVaziaError


def test_vazia():
    f = FilaDePrioridade()
    assert f.is_empty() and len(f) == 0 and list(f) == []


@pytest.mark.parametrize("operacao", ["remover_menor", "consultar_menor"])
def test_remocao_e_consulta_em_vazia_sao_tratadas(operacao):
    with pytest.raises(EstruturaVaziaError, match="fila de prioridade está vazia"):
        getattr(FilaDePrioridade(), operacao)()


def test_um_elemento():
    f = FilaDePrioridade()
    f.inserir("A", 3)
    assert f.consultar_menor() == "A" and len(f) == 1
    assert f.remover_menor() == "A" and f.is_empty()


def test_sai_sempre_o_menor():
    f = FilaDePrioridade()
    for valor, prioridade in [("c", 5), ("a", 1), ("d", 7), ("b", 3)]:
        f.inserir(valor, prioridade)
    assert [f.remover_menor() for _ in range(4)] == ["a", "b", "c", "d"]


def test_empate_sai_na_ordem_de_chegada():
    f = FilaDePrioridade()
    for valor in ["primeiro", "segundo", "terceiro"]:
        f.inserir(valor, 2)
    f.inserir("antes", 1)
    assert list(f) == ["antes", "primeiro", "segundo", "terceiro"]


def test_em_ordem_nao_altera_a_fila():
    f = FilaDePrioridade()
    for i in [4, 2, 9]:
        f.inserir(f"v{i}", i)
    assert list(f.em_ordem()) == [(2, "v2"), (4, "v4"), (9, "v9")]
    assert len(f) == 3 and f.consultar_menor() == "v2"


def test_tamanho_maximo():
    f = FilaDePrioridade()
    for i in range(5):
        f.inserir(i, i)
    f.remover_menor()
    f.inserir(9, 9)
    assert f.tamanho_maximo == 5


def test_equivale_a_ordenar_por_prioridade_e_chegada():
    rng = random.Random(42)
    f, esperado = FilaDePrioridade(), []
    for chegada in range(300):
        prioridade = rng.randint(0, 20)
        f.inserir(chegada, prioridade)
        esperado.append((prioridade, chegada))
        if rng.random() < 0.3:  # remoções intercaladas
            menor = min(esperado)
            esperado.remove(menor)
            assert f.remover_menor() == menor[1]
    assert list(f) == [chegada for _, chegada in sorted(esperado)]
