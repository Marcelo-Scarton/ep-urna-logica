"""Pilha (LIFO) com nós encadeados — implementação própria (seção 6.2 do enunciado).

Usos no jogo: pilha temporária e histórico de ações (Fase 2), histórico de estados para o
Desfazer (Fase 3) e DFS iterativa, se necessária.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from urna.core.no import EstruturaVaziaError, No


class Pilha:
    """Pilha LIFO: o último elemento empilhado é o primeiro a sair.

    O topo é o primeiro nó da cadeia; cada nó aponta para o que está abaixo dele.
    Todas as operações custam O(1).
    """

    def __init__(self) -> None:
        self._topo: No | None = None
        self._tamanho = 0
        self.tamanho_maximo = 0  # métrica da seção 15.1

    def push(self, valor: Any) -> None:
        """Empilha ``valor`` no topo."""
        self._topo = No(valor, self._topo)
        self._tamanho += 1
        self.tamanho_maximo = max(self.tamanho_maximo, self._tamanho)

    def pop(self) -> Any:
        """Remove e devolve o elemento do topo."""
        valor = self.peek()
        self._topo = self._topo.proximo
        self._tamanho -= 1
        return valor

    def peek(self) -> Any:
        """Devolve o elemento do topo, sem removê-lo."""
        if self._topo is None:
            raise EstruturaVaziaError("A pilha está vazia.")
        return self._topo.valor

    def is_empty(self) -> bool:
        return self._topo is None

    def __len__(self) -> int:
        return self._tamanho

    def __iter__(self) -> Iterator[Any]:
        """Percorre do topo para a base (ordem em que os elementos sairiam)."""
        no = self._topo
        while no is not None:
            yield no.valor
            no = no.proximo

    def __repr__(self) -> str:
        return f"Pilha(topo → {list(self)})"
