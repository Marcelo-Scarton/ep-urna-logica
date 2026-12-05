from dataclasses import dataclass

import pytest

from urna.core.gerador import GeradorDeLotes
from urna.core.ordenacao import ORDENADORES, BubbleSort, MergeSort, QuickSort, chave_por_campos

ALGORITMOS = list(ORDENADORES.values())
identidade = lambda x: x  # noqa: E731


@dataclass(frozen=True)
class Item:
    valor: int
    rotulo: str


@pytest.mark.parametrize("ordenador", ALGORITMOS, ids=lambda o: o.nome)
def test_lista_vazia(ordenador):
    r = ordenador.ordenar([], identidade)
    assert r.lista == []
    assert (r.comparacoes, r.movimentacoes) == (0, 0)


@pytest.mark.parametrize("ordenador", ALGORITMOS, ids=lambda o: o.nome)
def test_um_elemento(ordenador):
    r = ordenador.ordenar([5], identidade)
    assert r.lista == [5]
    assert (r.comparacoes, r.movimentacoes) == (0, 0)


@pytest.mark.parametrize("ordenador", ALGORITMOS, ids=lambda o: o.nome)
def test_ja_ordenada(ordenador):
    assert ordenador.ordenar([1, 2, 3, 4, 5], identidade).lista == [1, 2, 3, 4, 5]


@pytest.mark.parametrize("ordenador", ALGORITMOS, ids=lambda o: o.nome)
def test_ordem_inversa(ordenador):
    assert ordenador.ordenar([5, 4, 3, 2, 1], identidade).lista == [1, 2, 3, 4, 5]


@pytest.mark.parametrize("ordenador", ALGORITMOS, ids=lambda o: o.nome)
def test_valores_repetidos(ordenador):
    assert ordenador.ordenar([3, 1, 3, 2, 1], identidade).lista == [1, 1, 2, 3, 3]


@pytest.mark.parametrize("ordenador", ALGORITMOS, ids=lambda o: o.nome)
def test_nao_altera_a_lista_recebida(ordenador):
    original = [3, 1, 2]
    ordenador.ordenar(original, identidade)
    assert original == [3, 1, 2]


def test_bubble_parada_antecipada_em_lista_ordenada():
    """Lista já ordenada: uma única passada, n − 1 comparações e nenhuma movimentação."""
    r = BubbleSort().ordenar(list(range(10)), identidade)
    assert (r.comparacoes, r.movimentacoes) == (9, 0)


def test_merge_sempre_reescreve_os_elementos():
    """Mesmo já ordenada, cada nível da recursão reescreve os n elementos: n·log₂n escritas."""
    assert MergeSort().ordenar(list(range(8)), identidade).movimentacoes == 8 * 3


def test_bubble_pior_caso():
    """Ordem inversa: n(n−1)/2 comparações e cada comparação gera uma troca (2 escritas)."""
    r = BubbleSort().ordenar(list(range(10, 0, -1)), identidade)
    assert r.comparacoes == 45
    assert r.movimentacoes == 90


@pytest.mark.parametrize("ordenador", [o for o in ALGORITMOS if o.estavel], ids=lambda o: o.nome)
def test_estaveis_preservam_ordem_dos_empates(ordenador):
    itens = [Item(2, "a"), Item(1, "b"), Item(2, "c"), Item(1, "d")]
    r = ordenador.ordenar(itens, chave=lambda i: i.valor)
    assert [i.rotulo for i in r.lista] == ["b", "d", "a", "c"]


@pytest.mark.parametrize("ordenador", ALGORITMOS, ids=lambda o: o.nome)
@pytest.mark.parametrize("seed", range(5))
def test_chave_composta_em_registros(ordenador, seed):
    gerador = GeradorDeLotes(seed)
    lote = gerador.embaralhar(gerador.gerar(15))
    chave = chave_por_campos("zona", "secao", "timestamp")
    r = ordenador.ordenar(lote, chave)

    # Integridade (V1): nenhum registro perdido ou duplicado.
    assert sorted(x.id_registro for x in r.lista) == sorted(x.id_registro for x in lote)
    # Ordem (V2): cada registro é menor que o seguinte pela chave composta.
    assert all(chave(a) < chave(b) for a, b in zip(r.lista, r.lista[1:]))


def test_chave_por_campos_exige_ao_menos_um_campo():
    with pytest.raises(ValueError):
        chave_por_campos()


# --- Comparação entre os três algoritmos (seção 15) -----------------------------------------


@pytest.mark.parametrize("seed", range(10))
def test_tres_algoritmos_produzem_o_mesmo_resultado(seed):
    gerador = GeradorDeLotes(seed)
    lote = gerador.embaralhar(gerador.gerar(200))
    chave = chave_por_campos("zona", "secao", "timestamp")
    resultados = [[r.id_registro for r in o.ordenar(lote, chave).lista] for o in ALGORITMOS]
    esperado = [r.id_registro for r in sorted(lote, key=chave)]
    assert all(r == esperado for r in resultados)


def test_estabilidade_declarada():
    assert BubbleSort.estavel and MergeSort.estavel and not QuickSort.estavel


def test_quick_nao_e_estavel():
    """Um caso concreto em que o Quick Sort inverte dois elementos empatados."""
    itens = [Item(1, "a"), Item(1, "b"), Item(0, "c")]
    r = QuickSort().ordenar(itens, chave=lambda i: i.valor)
    assert [i.valor for i in r.lista] == [0, 1, 1]
    assert [i.rotulo for i in r.lista] == ["c", "b", "a"]


# --- Robustez do Quick Sort (seção 7 do modelo de dados) ------------------------------------


@pytest.mark.parametrize(
    "entrada",
    [list(range(5_000)), list(range(5_000, 0, -1)), [7] * 5_000, [i % 3 for i in range(5_000)]],
    ids=["ordenada", "invertida", "todos-iguais", "tres-valores"],
)
def test_quick_sem_pior_caso_nem_estouro_de_recursao(entrada):
    """Pivô do meio + Hoare + recursão na parte menor: O(n log n) comparações nesses casos."""
    r = QuickSort().ordenar(entrada, identidade)
    assert r.lista == sorted(entrada)
    assert r.comparacoes < 3 * 5_000 * 13  # ~n·log₂n·3; O(n²) seriam ~12,5 milhões
