"""Nós das estruturas encadeadas (pilha, fila e lista duplamente ligada) e erro de estrutura vazia."""

from __future__ import annotations

from typing import Any


class No:
    """Guarda um valor e a referência para o próximo nó da cadeia."""

    __slots__ = ("valor", "proximo")

    def __init__(self, valor: Any, proximo: No | None = None) -> None:
        self.valor = valor
        self.proximo = proximo


class EstruturaVaziaError(Exception):
    """Remoção ou consulta em estrutura vazia.

    É uma situação prevista (seção 6.4 do enunciado): a camada de jogo verifica
    ``is_empty()`` antes de remover e transforma o caso em uma mensagem ao jogador.
    """


class NoDuplo:
    """Guarda um valor e as referências para o nó anterior e o próximo (lista duplamente ligada)."""

    __slots__ = ("valor", "anterior", "proximo")

    def __init__(self, valor: Any) -> None:
        self.valor = valor
        self.anterior: NoDuplo | None = None
        self.proximo: NoDuplo | None = None
