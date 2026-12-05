"""Algoritmos de ordenação instrumentados (Etapa 3, seção 7 do modelo de dados).

Cada algoritmo é uma subclasse de :class:`Ordenador`, que concentra o que é comum a todos:
cópia da entrada, contagem de métricas e medição de tempo. As subclasses implementam apenas
o algoritmo em si, usando as operações instrumentadas da classe base.

Métricas com definição comum a todos os algoritmos:

* **comparação**: cada comparação entre as chaves de dois elementos;
* **movimentação**: cada escrita de um elemento em uma posição do vetor ordenado
  (uma troca conta 2).
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

Chave = Callable[[Any], Any]


def chave_por_campos(*campos: str) -> Chave:
    """Cria uma chave composta a partir de nomes de atributos, na ordem dada.

    Ex.: ``chave_por_campos("zona", "secao", "timestamp")``.
    """
    if not campos:
        raise ValueError("Informe ao menos um campo para a chave.")
    return lambda item: tuple(getattr(item, campo) for campo in campos)


@dataclass
class ResultadoOrdenacao:
    """Resultado de uma execução de ordenação."""

    algoritmo: str
    lista: list
    comparacoes: int
    movimentacoes: int
    tempo_ms: float


class Ordenador(ABC):
    """Classe base: executa o algoritmo sobre uma cópia da lista e mede o trabalho feito."""

    nome: str = ""
    estavel: bool = False

    def __init__(self) -> None:
        self._comparacoes = 0
        self._movimentacoes = 0

    def ordenar(self, itens: list, chave: Chave) -> ResultadoOrdenacao:
        """Ordena uma cópia de ``itens`` pela ``chave``; a lista recebida não é alterada.

        A chave de cada elemento é calculada **uma única vez**, antes de ordenar: o algoritmo
        trabalha sobre pares ``(chave, elemento)`` e compara apenas as chaves já prontas. Isso
        não altera comparações nem movimentações, mas evita recalcular a chave a cada
        comparação (o Bubble Sort com 5 000 registros cai de ~18 s para ~4 s).
        """
        self._comparacoes = self._movimentacoes = 0
        pares = [(chave(item), item) for item in itens]

        inicio = time.perf_counter()
        self._executar(pares)
        tempo_ms = (time.perf_counter() - inicio) * 1000

        lista = [item for _, item in pares]
        return ResultadoOrdenacao(self.nome, lista, self._comparacoes, self._movimentacoes, tempo_ms)

    @abstractmethod
    def _executar(self, lista: list) -> None:
        """Ordena no próprio lugar uma lista de pares ``(chave, elemento)``.

        As subclasses usam apenas as operações instrumentadas abaixo, que comparam pelas chaves.
        """

    # --- Operações instrumentadas -----------------------------------------------------

    def _maior(self, a: tuple, b: tuple) -> bool:
        """A chave de ``a`` é maior que a de ``b``? (conta 1 comparação)"""
        self._comparacoes += 1
        return a[0] > b[0]

    def _menor(self, a: tuple, b: tuple) -> bool:
        """A chave de ``a`` é menor que a de ``b``? (conta 1 comparação)"""
        self._comparacoes += 1
        return a[0] < b[0]

    def _trocar(self, lista: list, i: int, j: int) -> None:
        """Troca dois elementos de posição (conta 2 movimentações)."""
        lista[i], lista[j] = lista[j], lista[i]
        self._movimentacoes += 2

    def _escrever(self, lista: list, i: int, valor: Any) -> None:
        """Escreve um elemento em uma posição (conta 1 movimentação)."""
        lista[i] = valor
        self._movimentacoes += 1


class BubbleSort(Ordenador):
    """Bubble Sort estável, com parada antecipada.

    * Troca somente quando o elemento é *estritamente* maior que o seguinte, preservando a
      ordem relativa dos empates (estabilidade).
    * Se uma passada inteira não faz trocas, a lista já está ordenada e o algoritmo para:
      entrada já ordenada custa n − 1 comparações.
    """

    nome = "bubble"
    estavel = True

    def _executar(self, lista: list) -> None:
        for fim in range(len(lista) - 1, 0, -1):
            trocou = False
            for i in range(fim):
                if self._maior(lista[i], lista[i + 1]):
                    self._trocar(lista, i, i + 1)
                    trocou = True
            if not trocou:
                return


class MergeSort(Ordenador):
    """Merge Sort top-down recursivo, estável, O(n log n) em todos os casos.

    Divide a lista ao meio, ordena cada metade recursivamente e intercala as duas. Na
    intercalação, em caso de empate, toma primeiro o elemento da metade esquerda — é isso
    que preserva a ordem relativa dos empates (estabilidade).
    """

    nome = "merge"
    estavel = True

    def _executar(self, lista: list) -> None:
        self._ordenar(lista, 0, len(lista))

    def _ordenar(self, lista: list, inicio: int, fim: int) -> None:
        """Ordena ``lista[inicio:fim]``."""
        if fim - inicio <= 1:  # caso-base: 0 ou 1 elemento já está ordenado
            return
        meio = (inicio + fim) // 2
        self._ordenar(lista, inicio, meio)
        self._ordenar(lista, meio, fim)
        self._intercalar(lista, inicio, meio, fim)

    def _intercalar(self, lista: list, inicio: int, meio: int, fim: int) -> None:
        """Intercala as metades ordenadas ``[inicio:meio]`` e ``[meio:fim]``."""
        esquerda, direita = lista[inicio:meio], lista[meio:fim]  # cópias auxiliares
        i = j = 0
        destino = inicio
        while i < len(esquerda) and j < len(direita):
            if self._menor(direita[j], esquerda[i]):  # estritamente menor: empate fica com a esquerda
                self._escrever(lista, destino, direita[j])
                j += 1
            else:
                self._escrever(lista, destino, esquerda[i])
                i += 1
            destino += 1
        for valor in esquerda[i:] + direita[j:]:  # sobras de uma das metades
            self._escrever(lista, destino, valor)
            destino += 1


class QuickSort(Ordenador):
    """Quick Sort com pivô no elemento do meio e partição de Hoare. **Não é estável.**

    * Pivô do meio: entrada já ordenada ou invertida (casos de teste obrigatórios) não cai no
      pior caso O(n²), como aconteceria com o pivô no primeiro ou último elemento.
    * Partição de Hoare: distribui bem chaves repetidas (ex.: ordenar só por ``zona``, com 3
      valores distintos), caso em que a partição de Lomuto degrada para O(n²).
    * Recursão sempre na parte **menor** e laço na maior: profundidade O(log n), longe do
      limite de recursão do Python (~1 000 chamadas).
    """

    nome = "quick"
    estavel = False

    def _executar(self, lista: list) -> None:
        self._ordenar(lista, 0, len(lista) - 1)

    def _ordenar(self, lista: list, inicio: int, fim: int) -> None:
        """Ordena ``lista[inicio..fim]`` (limites inclusivos)."""
        while inicio < fim:  # caso-base implícito: 0 ou 1 elemento
            corte = self._particionar(lista, inicio, fim)
            if corte - inicio < fim - corte:
                self._ordenar(lista, inicio, corte)  # recursão na parte menor
                inicio = corte + 1  # a maior continua no laço
            else:
                self._ordenar(lista, corte + 1, fim)
                fim = corte

    def _particionar(self, lista: list, inicio: int, fim: int) -> int:
        """Partição de Hoare: devolve ``corte`` tal que ``[inicio..corte] ≤ pivô ≤ [corte+1..fim]``."""
        pivo = lista[(inicio + fim) // 2]
        i, j = inicio - 1, fim + 1
        while True:
            i += 1
            while self._menor(lista[i], pivo):
                i += 1
            j -= 1
            while self._maior(lista[j], pivo):
                j -= 1
            if i >= j:
                return j
            self._trocar(lista, i, j)


ORDENADORES: dict[str, Ordenador] = {
    ordenador.nome: ordenador for ordenador in (BubbleSort(), MergeSort(), QuickSort())
}
