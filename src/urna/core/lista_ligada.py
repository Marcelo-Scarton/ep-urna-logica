"""Lista duplamente ligada — implementação própria (seção 6.2 do enunciado).

Usos no jogo: lista de custódia e quarentena (Fases 2 e 5).

Por que **duplamente** ligada: o Desfazer da custódia remove do fim. Com encadeamento simples,
isso exigiria percorrer a lista até o penúltimo nó (O(n)); com o ponteiro ``anterior``, custa
O(1). O custo é um ponteiro extra por nó, irrelevante com poucas evidências.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from urna.core.no import EstruturaVaziaError, NoDuplo


class ListaDuplamenteLigada:
    """Sequência com inserção e remoção no início, no meio e no fim.

    Posições começam em 0. Custos: início e fim O(1); meio O(n), percorrendo a partir da
    extremidade mais próxima (no máximo n/2 passos).
    """

    def __init__(self) -> None:
        self._inicio: NoDuplo | None = None
        self._fim: NoDuplo | None = None
        self._tamanho = 0

    # --- Consulta ----------------------------------------------------------------------

    def is_empty(self) -> bool:
        return self._tamanho == 0

    def __len__(self) -> int:
        return self._tamanho

    @property
    def primeiro(self) -> Any:
        """Elemento do início."""
        self._exigir_nao_vazia()
        return self._inicio.valor

    @property
    def ultimo(self) -> Any:
        """Elemento do fim."""
        self._exigir_nao_vazia()
        return self._fim.valor

    def obter(self, posicao: int) -> Any:
        """Elemento na ``posicao``."""
        return self._no_em(posicao).valor

    def buscar(self, valor: Any) -> int | None:
        """Posição da primeira ocorrência de ``valor``, ou ``None`` se não existir."""
        for posicao, atual in enumerate(self):
            if atual == valor:
                return posicao
        return None

    def __contains__(self, valor: Any) -> bool:
        return self.buscar(valor) is not None

    # --- Percurso ----------------------------------------------------------------------

    def __iter__(self) -> Iterator[Any]:
        """Percorre do início para o fim."""
        no = self._inicio
        while no is not None:
            yield no.valor
            no = no.proximo

    def __reversed__(self) -> Iterator[Any]:
        """Percorre do fim para o início, pelos ponteiros ``anterior``."""
        no = self._fim
        while no is not None:
            yield no.valor
            no = no.anterior

    def __repr__(self) -> str:
        return f"ListaDuplamenteLigada({list(self)})"

    # --- Inserção ----------------------------------------------------------------------

    def inserir_inicio(self, valor: Any) -> None:
        self.inserir_em(0, valor)

    def inserir_fim(self, valor: Any) -> None:
        self.inserir_em(self._tamanho, valor)

    def inserir_em(self, posicao: int, valor: Any) -> None:
        """Insere ``valor`` de modo que ele passe a ocupar a ``posicao`` (0 a ``len``)."""
        if not 0 <= posicao <= self._tamanho:
            raise IndexError(f"Posição {posicao} inválida para inserção (0 a {self._tamanho}).")
        novo = NoDuplo(valor)
        if posicao == self._tamanho:  # no fim (inclui a lista vazia)
            novo.anterior = self._fim
            if self._fim is None:
                self._inicio = novo
            else:
                self._fim.proximo = novo
            self._fim = novo
        else:  # antes do nó que hoje ocupa a posição
            seguinte = self._no_em(posicao)
            novo.proximo = seguinte
            novo.anterior = seguinte.anterior
            if seguinte.anterior is None:
                self._inicio = novo
            else:
                seguinte.anterior.proximo = novo
            seguinte.anterior = novo
        self._tamanho += 1

    # --- Remoção -----------------------------------------------------------------------

    def remover_inicio(self) -> Any:
        self._exigir_nao_vazia()
        return self._desligar(self._inicio)

    def remover_fim(self) -> Any:
        self._exigir_nao_vazia()
        return self._desligar(self._fim)

    def remover_em(self, posicao: int) -> Any:
        """Remove e devolve o elemento na ``posicao``."""
        return self._desligar(self._no_em(posicao))

    def remover(self, valor: Any) -> bool:
        """Remove a primeira ocorrência de ``valor``; ``False`` se ele não existir."""
        no = self._inicio
        while no is not None:
            if no.valor == valor:
                self._desligar(no)
                return True
            no = no.proximo
        return False

    # --- Auxiliares --------------------------------------------------------------------

    def _desligar(self, no: NoDuplo) -> Any:
        """Retira ``no`` da cadeia, religando vizinhos e extremidades, em O(1)."""
        if no.anterior is None:
            self._inicio = no.proximo
        else:
            no.anterior.proximo = no.proximo
        if no.proximo is None:
            self._fim = no.anterior
        else:
            no.proximo.anterior = no.anterior
        no.anterior = no.proximo = None
        self._tamanho -= 1
        return no.valor

    def _no_em(self, posicao: int) -> NoDuplo:
        """Nó na ``posicao``, percorrendo a partir da extremidade mais próxima."""
        if not 0 <= posicao < self._tamanho:
            raise IndexError(f"Posição {posicao} inválida (lista com {self._tamanho} elementos).")
        if posicao < self._tamanho // 2:
            no = self._inicio
            for _ in range(posicao):
                no = no.proximo
        else:
            no = self._fim
            for _ in range(self._tamanho - 1 - posicao):
                no = no.anterior
        return no

    def _exigir_nao_vazia(self) -> None:
        if self._tamanho == 0:
            raise EstruturaVaziaError("A lista está vazia.")
