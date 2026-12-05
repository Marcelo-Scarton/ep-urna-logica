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
        self._chave: Chave = lambda item: item
        self._comparacoes = 0
        self._movimentacoes = 0

    def ordenar(self, itens: list, chave: Chave) -> ResultadoOrdenacao:
        """Ordena uma cópia de ``itens`` pela ``chave``; a lista recebida não é alterada."""
        self._chave = chave
        self._comparacoes = self._movimentacoes = 0
        lista = list(itens)

        inicio = time.perf_counter()
        self._executar(lista)
        tempo_ms = (time.perf_counter() - inicio) * 1000

        return ResultadoOrdenacao(self.nome, lista, self._comparacoes, self._movimentacoes, tempo_ms)

    @abstractmethod
    def _executar(self, lista: list) -> None:
        """Ordena ``lista`` no próprio lugar, usando as operações instrumentadas abaixo."""

    # --- Operações instrumentadas -----------------------------------------------------

    def _maior(self, a: Any, b: Any) -> bool:
        """Compara as chaves de dois elementos (conta 1 comparação)."""
        self._comparacoes += 1
        return self._chave(a) > self._chave(b)

    def _trocar(self, lista: list, i: int, j: int) -> None:
        """Troca dois elementos de posição (conta 2 movimentações)."""
        lista[i], lista[j] = lista[j], lista[i]
        self._movimentacoes += 2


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


ORDENADORES: dict[str, Ordenador] = {
    ordenador.nome: ordenador for ordenador in (BubbleSort(),)
}
