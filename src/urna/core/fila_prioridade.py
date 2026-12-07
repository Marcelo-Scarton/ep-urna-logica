"""Fila de prioridade com heap mínimo — implementação própria (bônus, seção 18 do enunciado).

Uso no jogo: fronteira do A* (``core/busca.py``), que sempre expande a situação de menor nota
f = g + h.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from urna.core.no import EstruturaVaziaError


class FilaDePrioridade:
    """Sai sempre o elemento de **menor** prioridade; entre prioridades iguais, o que entrou
    primeiro (assim o resultado não depende de detalhes do heap e é sempre o mesmo).

    Heap binário num vetor: o pai de ``i`` está em ``(i - 1) // 2`` e os filhos em ``2i + 1`` e
    ``2i + 2``; nenhum pai é maior que seus filhos, então o menor está em ``[0]``. Inserir e
    remover custam O(log n) (sobe ou desce um nível por troca); consultar o menor, O(1).
    """

    def __init__(self) -> None:
        self._heap: list[tuple[Any, int, Any]] = []  # (prioridade, ordem de chegada, valor)
        self._chegadas = 0
        self.tamanho_maximo = 0  # métrica da seção 15.1

    def inserir(self, valor: Any, prioridade: Any) -> None:
        self._heap.append((prioridade, self._chegadas, valor))
        self._chegadas += 1
        self._subir(len(self._heap) - 1)
        self.tamanho_maximo = max(self.tamanho_maximo, len(self._heap))

    def remover_menor(self) -> Any:
        """Remove e devolve o valor de menor prioridade."""
        if not self._heap:
            raise EstruturaVaziaError("A fila de prioridade está vazia.")
        menor = self._heap[0]
        ultimo = self._heap.pop()
        if self._heap:
            self._heap[0] = ultimo
            self._descer(0)
        return menor[2]

    def consultar_menor(self) -> Any:
        """Valor de menor prioridade, sem removê-lo."""
        if not self._heap:
            raise EstruturaVaziaError("A fila de prioridade está vazia.")
        return self._heap[0][2]

    def is_empty(self) -> bool:
        return not self._heap

    def __len__(self) -> int:
        return len(self._heap)

    def em_ordem(self) -> Iterator[tuple[Any, Any]]:
        """Pares (prioridade, valor) na ordem em que sairiam, sem alterar a fila. O(n log n)."""
        copia = FilaDePrioridade()
        copia._heap = list(self._heap)
        while copia._heap:
            prioridade = copia._heap[0][0]
            yield prioridade, copia.remover_menor()

    def __iter__(self) -> Iterator[Any]:
        """Valores na ordem de saída."""
        for _, valor in self.em_ordem():
            yield valor

    def __repr__(self) -> str:
        return f"FilaDePrioridade({list(self.em_ordem())})"

    # --- Auxiliares ----------------------------------------------------------------------------

    def _menor(self, i: int, j: int) -> bool:
        """O item em ``i`` sai antes do item em ``j``? (prioridade, depois ordem de chegada)"""
        return self._heap[i][:2] < self._heap[j][:2]

    def _trocar(self, i: int, j: int) -> None:
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]

    def _subir(self, i: int) -> None:
        while i > 0:
            pai = (i - 1) // 2
            if not self._menor(i, pai):
                return
            self._trocar(i, pai)
            i = pai

    def _descer(self, i: int) -> None:
        n = len(self._heap)
        while True:
            menor = i
            for filho in (2 * i + 1, 2 * i + 2):
                if filho < n and self._menor(filho, menor):
                    menor = filho
            if menor == i:
                return
            self._trocar(i, menor)
            i = menor
