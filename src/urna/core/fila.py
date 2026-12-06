"""Fila (FIFO) com nós encadeados — implementação própria (seção 6.2 do enunciado).

Usos no jogo: fila de entrada de evidências (Fases 2 e 5) e fronteira da BFS (Fases 3–5).
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from urna.core.no import EstruturaVaziaError, No


class Fila:
    """Fila FIFO: os elementos saem na ordem em que entraram.

    Mantém referências para o início (por onde sai) e para o fim (por onde entra), de modo
    que todas as operações custam O(1). Uma ``list`` do Python com ``pop(0)`` custaria O(n).
    """

    def __init__(self) -> None:
        self._inicio: No | None = None
        self._fim: No | None = None
        self._tamanho = 0
        self.tamanho_maximo = 0  # métrica da seção 15.1

    def enqueue(self, valor: Any) -> None:
        """Insere ``valor`` no fim da fila."""
        no = No(valor)
        if self._fim is None:
            self._inicio = no
        else:
            self._fim.proximo = no
        self._fim = no
        self._tamanho += 1
        self.tamanho_maximo = max(self.tamanho_maximo, self._tamanho)

    def dequeue(self) -> Any:
        """Remove e devolve o elemento do início."""
        valor = self.peek()
        self._inicio = self._inicio.proximo
        if self._inicio is None:
            self._fim = None
        self._tamanho -= 1
        return valor

    def peek(self) -> Any:
        """Devolve o elemento do início (front), sem removê-lo."""
        if self._inicio is None:
            raise EstruturaVaziaError("A fila está vazia.")
        return self._inicio.valor

    def is_empty(self) -> bool:
        return self._inicio is None

    def __len__(self) -> int:
        return self._tamanho

    def __iter__(self) -> Iterator[Any]:
        """Percorre do início para o fim (ordem de saída)."""
        no = self._inicio
        while no is not None:
            yield no.valor
            no = no.proximo

    def __repr__(self) -> str:
        return f"Fila(início → {list(self)})"
