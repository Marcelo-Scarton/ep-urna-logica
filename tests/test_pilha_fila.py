"""Testes mínimos da seção 15: vazia, um elemento, múltiplas operações, consulta e remoção vazia."""

import pytest

from urna.core.fila import Fila
from urna.core.no import EstruturaVaziaError
from urna.core.pilha import Pilha

# --- Pilha -----------------------------------------------------------------------------


def test_pilha_vazia():
    p = Pilha()
    assert p.is_empty()
    assert len(p) == 0
    assert list(p) == []


@pytest.mark.parametrize("operacao", ["pop", "peek"])
def test_pilha_vazia_remocao_e_consulta_sao_tratadas(operacao):
    with pytest.raises(EstruturaVaziaError, match="pilha está vazia"):
        getattr(Pilha(), operacao)()


def test_pilha_um_elemento():
    p = Pilha()
    p.push("E1")
    assert not p.is_empty()
    assert p.peek() == "E1"
    assert len(p) == 1
    assert p.pop() == "E1"
    assert p.is_empty()


def test_pilha_lifo_com_multiplos_push_e_pop():
    p = Pilha()
    for e in ["E1", "E2", "E3"]:
        p.push(e)
    assert list(p) == ["E3", "E2", "E1"]  # do topo para a base
    assert p.pop() == "E3"
    p.push("E4")
    assert [p.pop(), p.pop(), p.pop()] == ["E4", "E2", "E1"]
    assert p.is_empty()


def test_pilha_peek_nao_remove():
    p = Pilha()
    p.push(1)
    p.peek()
    assert len(p) == 1


def test_pilha_reutilizavel_apos_esvaziar():
    p = Pilha()
    p.push(1)
    p.pop()
    p.push(2)
    assert p.peek() == 2


def test_pilha_tamanho_maximo():
    p = Pilha()
    for i in range(3):
        p.push(i)
    p.pop()
    p.pop()
    p.push(9)
    assert p.tamanho_maximo == 3


# --- Fila ------------------------------------------------------------------------------


def test_fila_vazia():
    f = Fila()
    assert f.is_empty()
    assert len(f) == 0
    assert list(f) == []


@pytest.mark.parametrize("operacao", ["dequeue", "peek"])
def test_fila_vazia_remocao_e_consulta_sao_tratadas(operacao):
    with pytest.raises(EstruturaVaziaError, match="fila está vazia"):
        getattr(Fila(), operacao)()


def test_fila_um_elemento():
    f = Fila()
    f.enqueue("E1")
    assert f.peek() == "E1"
    assert len(f) == 1
    assert f.dequeue() == "E1"
    assert f.is_empty()


def test_fila_fifo_com_multiplos_enqueue_e_dequeue():
    f = Fila()
    for e in ["E1", "E2", "E3"]:
        f.enqueue(e)
    assert list(f) == ["E1", "E2", "E3"]
    assert f.dequeue() == "E1"
    f.enqueue("E4")
    assert [f.dequeue(), f.dequeue(), f.dequeue()] == ["E2", "E3", "E4"]
    assert f.is_empty()


def test_fila_reutilizavel_apos_esvaziar():
    """Após esvaziar, o ponteiro de fim também precisa ser reiniciado."""
    f = Fila()
    f.enqueue(1)
    f.dequeue()
    f.enqueue(2)
    f.enqueue(3)
    assert list(f) == [2, 3]
    assert f.dequeue() == 2


def test_fila_tamanho_maximo():
    f = Fila()
    for i in range(4):
        f.enqueue(i)
    f.dequeue()
    f.enqueue(9)
    assert f.tamanho_maximo == 4


def test_fila_de_entrada_do_enigma_da_fase2():
    """A fila entrega as evidências exatamente na ordem de chegada."""
    f = Fila()
    for e in ["E1", "E2", "E3", "E4", "E5", "E6"]:
        f.enqueue(e)
    assert [f.dequeue() for _ in range(6)] == ["E1", "E2", "E3", "E4", "E5", "E6"]
