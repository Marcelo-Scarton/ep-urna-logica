"""Busca passo a passo: a árvore de busca, a fila (BFS) e a pilha (DFS) a cada expansão.

Bônus (seção 18 do enunciado): visualização animada das estruturas. A busca roda uma vez, com
``registrar_passos``; cada quadro é recortado do registro, sem refazer a busca até o passo.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from urna.core.busca import (
    BuscaAEstrela,
    BuscaEmLargura,
    BuscaEmProfundidade,
    NoDeBusca,
    ResultadoExploracao,
)
from urna.game.solver import Cenario

BUSCAS = {"bfs": BuscaEmLargura, "dfs": BuscaEmProfundidade, "aestrela": BuscaAEstrela}


@dataclass(frozen=True)
class QuadroDaBusca:
    """A busca depois de ``passo`` expansões (0 = antes da primeira)."""

    algoritmo: str
    passo: int
    total: int
    arvore: list[NoDeBusca]  # nós descobertos até aqui, na ordem de descoberta
    novos: list[NoDeBusca]  # descobertos neste passo
    atual: NoDeBusca | None  # expandido neste passo
    fronteira: list[Any]  # BFS: a fila (frente primeiro); DFS: o caminho até o atual; A*: em ordem de nota
    solucao: list[NoDeBusca]  # caminho da solução, só no último passo

    @property
    def terminou(self) -> bool:
        return self.passo == self.total


class BuscaPassoAPasso:
    """Uma BFS ou DFS no cenário, com os quadros de cada passo."""

    def __init__(self, cenario: Cenario, algoritmo: str) -> None:
        if algoritmo not in BUSCAS:
            raise ValueError(f"Algoritmo desconhecido: {algoritmo!r}.")
        self.cenario = cenario
        self.algoritmo = algoritmo
        self.problema = cenario.problema()
        self.resultado: ResultadoExploracao = BUSCAS[algoritmo](registrar_passos=True).executar(self.problema)

    def nota(self, estado) -> tuple[int, float]:
        """(g, h) do A*: créditos já gastos e a estimativa do que falta."""
        return self.cenario.inicial.creditos - estado.creditos, self.problema.estimativa(estado)

    @property
    def total(self) -> int:
        return len(self.resultado.passos)

    def quadro(self, passo: int) -> QuadroDaBusca:
        """Quadro do ``passo``, limitado a 0..total."""
        r = self.resultado
        passo = max(0, min(passo, self.total))
        if passo == 0:
            raiz = r.arvore[0]
            return QuadroDaBusca(self.algoritmo, 0, self.total, [raiz], [raiz], None, [raiz.estado], [])
        atual = r.passos[passo - 1]
        antes = r.passos[passo - 2].descobertos if passo > 1 else 1
        arvore = r.arvore[: atual.descobertos]
        terminou = passo == self.total
        return QuadroDaBusca(
            self.algoritmo, passo, self.total, arvore, arvore[antes:], atual.no, atual.fronteira,
            self._solucao() if terminou else [],
        )

    def _solucao(self) -> list[NoDeBusca]:
        if not self.resultado.encontrou:
            return []
        final = next(no for no in self.resultado.arvore if no.estado == self.resultado.caminho[-1][1])
        caminho = []
        while final is not None:
            caminho.append(final)
            final = final.pai
        return caminho[::-1]
