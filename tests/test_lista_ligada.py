"""Testes da lista duplamente ligada.

Casos mínimos da seção 15: inserção no início/meio/fim, remoção no início/meio/fim, busca,
lista vazia e elemento inexistente. Acrescentados: posições inválidas, integridade dos
ponteiros ``anterior`` (percurso reverso) e comparação com uma lista de referência em
sequências aleatórias de operações (seed fixa).
"""

import random

import pytest

from urna.core.lista_ligada import ListaDuplamenteLigada
from urna.core.no import EstruturaVaziaError


def lista_com(*valores):
    lista = ListaDuplamenteLigada()
    for v in valores:
        lista.inserir_fim(v)
    return lista


def assert_conteudo(lista, esperado):
    """Confere o conteúdo nos dois sentidos: valida ``proximo`` e ``anterior``."""
    assert list(lista) == esperado
    assert list(reversed(lista)) == esperado[::-1]
    assert len(lista) == len(esperado)
    assert lista.is_empty() == (not esperado)


# --- Lista vazia -------------------------------------------------------------------------


def test_lista_vazia():
    assert_conteudo(ListaDuplamenteLigada(), [])


@pytest.mark.parametrize("operacao", ["remover_inicio", "remover_fim"])
def test_remocao_em_lista_vazia_e_tratada(operacao):
    with pytest.raises(EstruturaVaziaError, match="lista está vazia"):
        getattr(ListaDuplamenteLigada(), operacao)()


@pytest.mark.parametrize("consulta", ["primeiro", "ultimo"])
def test_consulta_de_extremidade_em_lista_vazia(consulta):
    with pytest.raises(EstruturaVaziaError):
        getattr(ListaDuplamenteLigada(), consulta)


def test_busca_em_lista_vazia():
    lista = ListaDuplamenteLigada()
    assert lista.buscar("E1") is None
    assert "E1" not in lista
    assert lista.remover("E1") is False


# --- Um elemento -------------------------------------------------------------------------


@pytest.mark.parametrize("remocao", ["remover_inicio", "remover_fim"])
def test_um_elemento_inserir_e_remover_volta_a_vazia(remocao):
    lista = lista_com("E1")
    assert lista.primeiro == lista.ultimo == "E1"
    assert getattr(lista, remocao)() == "E1"
    assert_conteudo(lista, [])
    lista.inserir_fim("E2")  # extremidades foram reiniciadas corretamente
    assert_conteudo(lista, ["E2"])


# --- Inserção ------------------------------------------------------------------------------


def test_inserir_no_inicio():
    lista = lista_com("B", "C")
    lista.inserir_inicio("A")
    assert_conteudo(lista, ["A", "B", "C"])
    assert lista.primeiro == "A"


def test_inserir_no_fim():
    lista = lista_com("A", "B")
    lista.inserir_fim("C")
    assert_conteudo(lista, ["A", "B", "C"])
    assert lista.ultimo == "C"


@pytest.mark.parametrize("posicao, esperado", [(1, ["A", "X", "B", "C", "D"]), (3, ["A", "B", "C", "X", "D"])])
def test_inserir_no_meio(posicao, esperado):
    """Posições na primeira e na segunda metade (percurso a partir do início e do fim)."""
    lista = lista_com("A", "B", "C", "D")
    lista.inserir_em(posicao, "X")
    assert_conteudo(lista, esperado)


@pytest.mark.parametrize("posicao", [-1, 4])
def test_inserir_em_posicao_invalida(posicao):
    lista = lista_com("A", "B", "C")
    with pytest.raises(IndexError):
        lista.inserir_em(posicao, "X")
    assert_conteudo(lista, ["A", "B", "C"])  # tentativa inválida não corrompe a lista


# --- Remoção -------------------------------------------------------------------------------


def test_remover_do_inicio():
    lista = lista_com("A", "B", "C")
    assert lista.remover_inicio() == "A"
    assert_conteudo(lista, ["B", "C"])


def test_remover_do_fim():
    """Operação do Desfazer da custódia."""
    lista = lista_com("A", "B", "C")
    assert lista.remover_fim() == "C"
    assert_conteudo(lista, ["A", "B"])


@pytest.mark.parametrize("posicao, removido, esperado", [(1, "B", ["A", "C", "D"]), (2, "C", ["A", "B", "D"])])
def test_remover_do_meio(posicao, removido, esperado):
    lista = lista_com("A", "B", "C", "D")
    assert lista.remover_em(posicao) == removido
    assert_conteudo(lista, esperado)


def test_remover_por_valor():
    lista = lista_com("A", "B", "C")
    assert lista.remover("B") is True
    assert_conteudo(lista, ["A", "C"])


def test_remover_elemento_inexistente():
    lista = lista_com("A", "B")
    assert lista.remover("Z") is False
    assert_conteudo(lista, ["A", "B"])


@pytest.mark.parametrize("posicao", [-1, 3])
def test_remover_em_posicao_invalida(posicao):
    lista = lista_com("A", "B", "C")
    with pytest.raises(IndexError):
        lista.remover_em(posicao)
    assert_conteudo(lista, ["A", "B", "C"])


# --- Busca e acesso --------------------------------------------------------------------------


def test_buscar_elemento_existente_e_inexistente():
    lista = lista_com("E2", "E4", "E1")
    assert lista.buscar("E4") == 1
    assert "E1" in lista
    assert lista.buscar("E9") is None
    assert "E9" not in lista


def test_buscar_devolve_primeira_ocorrencia():
    assert lista_com("A", "B", "A").buscar("A") == 0


def test_obter_por_posicao():
    lista = lista_com("A", "B", "C", "D", "E")
    assert [lista.obter(i) for i in range(5)] == ["A", "B", "C", "D", "E"]
    with pytest.raises(IndexError):
        lista.obter(5)


# --- Sequências aleatórias contra uma lista de referência ----------------------------------


@pytest.mark.parametrize("seed", range(10))
def test_operacoes_aleatorias_equivalem_a_lista_de_referencia(seed):
    rng = random.Random(seed)
    lista, referencia = ListaDuplamenteLigada(), []
    for valor in range(300):
        operacao = rng.choice(["inserir", "remover_posicao", "remover_valor", "remover_fim"])
        if operacao == "inserir" or not referencia:
            posicao = rng.randint(0, len(referencia))
            lista.inserir_em(posicao, valor)
            referencia.insert(posicao, valor)
        elif operacao == "remover_posicao":
            posicao = rng.randrange(len(referencia))
            assert lista.remover_em(posicao) == referencia.pop(posicao)
        elif operacao == "remover_valor":
            alvo = rng.choice(referencia)
            assert lista.remover(alvo)
            referencia.remove(alvo)
        else:
            assert lista.remover_fim() == referencia.pop()
        assert_conteudo(lista, referencia)
