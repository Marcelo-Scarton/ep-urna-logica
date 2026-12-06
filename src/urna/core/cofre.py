"""Cofre de estados: controle de visitados com a árvore AVL (Fase 4; seção 8 do enunciado).

Cada nó guarda a chave **e** o estado completo. Ao registrar um estado cuja chave já existe, o
cofre compara o estado guardado com o novo:

* iguais → **repetido** (o mesmo estado, alcançado por outro caminho);
* diferentes → **colisão** (dois estados distintos receberam a mesma chave: a chave está
  incompleta e a busca vai descartar um estado que deveria explorar).
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Hashable

from urna.core.avl import ArvoreAVL, ResultadoBusca


class Classificacao(Enum):
    NOVO = "novo"
    REPETIDO = "repetido"
    COLISAO = "colisão"


class CofreDeEstados:
    """Estados visitados indexados por chave em uma AVL, com contadores para as métricas."""

    def __init__(self, registrar_eventos: bool = False) -> None:
        self.arvore = ArvoreAVL(registrar_eventos=registrar_eventos)
        self.repetidos = 0
        self.colisoes = 0

    def registrar(self, chave: Hashable, estado: Any) -> Classificacao:
        """Tenta guardar ``estado`` sob ``chave`` e classifica o resultado. O(log n)."""
        insercao = self.arvore.inserir(chave, estado)
        if insercao.inserido:
            return Classificacao.NOVO
        if insercao.valor == estado:
            self.repetidos += 1
            return Classificacao.REPETIDO
        self.colisoes += 1
        return Classificacao.COLISAO

    def buscar(self, chave: Hashable) -> ResultadoBusca:
        """Consulta ao cofre, com o caminho percorrido na árvore (seção 8.3)."""
        return self.arvore.buscar(chave)

    def __contains__(self, chave: Hashable) -> bool:
        return chave in self.arvore

    @property
    def inseridos(self) -> int:
        return len(self.arvore)

    @property
    def altura(self) -> int:
        return self.arvore.altura

    @property
    def rotacoes(self) -> int:
        return self.arvore.total_rotacoes
