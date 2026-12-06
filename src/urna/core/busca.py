"""BFS e DFS sobre um problema de busca genérico (seções 7.2 e 9.2 do enunciado).

O mesmo código de busca serve a dois tipos de problema:

* ``ProblemaNoGrafo``: percorre os **vértices** de um grafo, sem regras de jogo. É o "grafo
  pequeno conhecido" da Etapa 8 do roteiro, para conferir a ordem de visita.
* ``ProblemaDoMapa``: percorre o **espaço de estados** (posição, pistas, créditos), um grafo
  implícito cujos vizinhos são gerados por ``RegrasDeMovimento`` — as mesmas regras do modo
  manual.

Controle de visitados: cada estado é marcado ao ser **descoberto** (BFS: ao entrar na fila; DFS:
ao entrar na recursão), pela sua chave. Assim, nenhum estado é enfileirado ou visitado duas vezes.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Hashable

from urna.core.estado import Estado, RegrasDeMovimento
from urna.core.fila import Fila
from urna.core.grafo import Grafo

# --- Problemas de busca ------------------------------------------------------------------------


class ProblemaDeBusca(ABC):
    """O que a busca precisa saber: de onde parte, onde chega, como avança e como identificar
    um estado já visto."""

    @property
    @abstractmethod
    def inicial(self) -> Any: ...

    @abstractmethod
    def objetivo(self, estado: Any) -> bool: ...

    @abstractmethod
    def sucessores(self, estado: Any) -> list[tuple[str, Any]]:
        """Pares (ação, próximo estado) em ordem determinística."""

    @abstractmethod
    def chave(self, estado: Any) -> Hashable:
        """Identificação do estado no controle de visitados."""


class ProblemaNoGrafo(ProblemaDeBusca):
    """Percurso simples de vértices: o estado é o próprio id do vértice."""

    def __init__(self, grafo: Grafo, origem: str, destino: str | None = None) -> None:
        self.grafo = grafo
        self._origem = origem
        self.destino = destino  # None: percorre tudo o que for alcançável

    @property
    def inicial(self) -> str:
        return self._origem

    def objetivo(self, estado: str) -> bool:
        return estado == self.destino

    def sucessores(self, estado: str) -> list[tuple[str, str]]:
        return [(vizinho, vizinho) for vizinho in self.grafo.vizinhos(estado)]

    def chave(self, estado: str) -> str:
        return estado


class ProblemaDoMapa(ProblemaDeBusca):
    """Busca no espaço de estados do jogo, com as regras M1–M3."""

    def __init__(self, regras: RegrasDeMovimento, inicial: Estado, destino: str) -> None:
        self.regras = regras
        self._inicial = inicial
        self.destino = destino

    @property
    def inicial(self) -> Estado:
        return self._inicial

    def objetivo(self, estado: Estado) -> bool:
        # A porta do destino já impede a entrada sem as pistas exigidas (regra M2).
        return estado.posicao == self.destino

    def sucessores(self, estado: Estado) -> list[tuple[str, Estado]]:
        return self.regras.sucessores(estado)

    def chave(self, estado: Estado) -> tuple:
        return estado.chave()


# --- Árvore de busca e resultado -----------------------------------------------------------------


@dataclass(frozen=True)
class NoDeBusca:
    """Nó da árvore de busca (seção 9.2): o estado, quem o gerou e com qual ação."""

    estado: Any
    pai: NoDeBusca | None = None
    acao: str | None = None
    profundidade: int = 0

    def filho(self, acao: str, estado: Any) -> NoDeBusca:
        return NoDeBusca(estado, self, acao, self.profundidade + 1)

    def caminho(self) -> list[tuple[str | None, Any]]:
        """Pares (ação, estado) da raiz até este nó, seguindo os ponteiros ``pai``."""
        passos = []
        no: NoDeBusca | None = self
        while no is not None:
            passos.append((no.acao, no.estado))
            no = no.pai
        passos.reverse()
        return passos


@dataclass
class ResultadoExploracao:
    """Resultado de uma execução de BFS ou DFS (docs/03-modelo-de-dados.md, seção 5.3)."""

    algoritmo: str
    encontrou: bool
    caminho: list[tuple[str | None, Any]] = field(default_factory=list)
    ordem_visita: list[Any] = field(default_factory=list)  # estados na ordem em que foram expandidos
    arvore: list[NoDeBusca] = field(default_factory=list)  # todos os nós descobertos
    max_fronteira: int = 0  # BFS: maior tamanho da fila; DFS: maior profundidade da recursão
    tempo_ms: float = 0.0

    @property
    def custo(self) -> int | None:
        """Número de travessias da rota (o custo é uniforme no jogo)."""
        return len(self.caminho) - 1 if self.encontrou else None

    @property
    def estados_explorados(self) -> int:
        return len(self.ordem_visita)

    @property
    def acoes(self) -> list[str]:
        return [acao for acao, _ in self.caminho[1:]]


# --- Algoritmos ------------------------------------------------------------------------------------


class Busca(ABC):
    """Base das buscas: controle de visitados, árvore de busca e medição de tempo."""

    nome = ""

    def executar(self, problema: ProblemaDeBusca) -> ResultadoExploracao:
        self._problema = problema
        self._visitados: set[Hashable] = set()
        self._resultado = ResultadoExploracao(self.nome, encontrou=False)

        inicio = time.perf_counter()
        raiz = NoDeBusca(problema.inicial)
        self._descobrir(raiz)
        final = self._buscar(raiz)
        self._resultado.tempo_ms = (time.perf_counter() - inicio) * 1000

        if final is not None:
            self._resultado.encontrou = True
            self._resultado.caminho = final.caminho()
        return self._resultado

    @abstractmethod
    def _buscar(self, raiz: NoDeBusca) -> NoDeBusca | None:
        """Explora a partir de ``raiz``; devolve o nó do objetivo ou ``None``."""

    def _descobrir(self, no: NoDeBusca) -> bool:
        """Marca o estado como visitado; ``False`` se ele já havia sido descoberto."""
        chave = self._problema.chave(no.estado)
        if chave in self._visitados:
            return False
        self._visitados.add(chave)
        self._resultado.arvore.append(no)
        return True

    def _expandir(self, no: NoDeBusca) -> None:
        self._resultado.ordem_visita.append(no.estado)


class BuscaEmLargura(Busca):
    """BFS iterativa com a fila própria.

    Explora em níveis: todos os estados a 1 travessia, depois a 2, e assim por diante. Por isso,
    a primeira vez que chega ao objetivo é pelo **menor número de arestas** — que é o menor
    custo quando todas as arestas custam o mesmo (o caso do jogo). Com custos diferentes, isso
    não vale.
    """

    nome = "bfs"

    def _buscar(self, raiz: NoDeBusca) -> NoDeBusca | None:
        fila = Fila()
        fila.enqueue(raiz)
        try:
            while not fila.is_empty():
                no = fila.dequeue()
                self._expandir(no)
                if self._problema.objetivo(no.estado):
                    return no
                for acao, sucessor in self._problema.sucessores(no.estado):
                    filho = no.filho(acao, sucessor)
                    if self._descobrir(filho):
                        fila.enqueue(filho)
            return None
        finally:
            self._resultado.max_fronteira = fila.tamanho_maximo


class BuscaEmProfundidade(Busca):
    """DFS recursiva: segue um caminho até o fim antes de voltar (backtracking).

    * Caso-base de sucesso: o estado atual é o objetivo.
    * Caso-base de falha: nenhum sucessor ainda não visitado (inclui ficar sem créditos).
    * Chamada recursiva: uma para cada sucessor ainda não visitado, em ordem.

    Para na **primeira** solução encontrada, que não é necessariamente a mais curta. A pilha
    é a própria pilha de chamadas; a profundidade é limitada pelos créditos (no mapa) ou pelo
    número de vértices (no grafo).
    """

    nome = "dfs"

    def _buscar(self, raiz: NoDeBusca) -> NoDeBusca | None:
        return self._visitar(raiz)

    def _visitar(self, no: NoDeBusca) -> NoDeBusca | None:
        self._expandir(no)
        self._resultado.max_fronteira = max(self._resultado.max_fronteira, no.profundidade)
        if self._problema.objetivo(no.estado):
            return no
        for acao, sucessor in self._problema.sucessores(no.estado):
            filho = no.filho(acao, sucessor)
            if self._descobrir(filho):
                encontrado = self._visitar(filho)
                if encontrado is not None:
                    return encontrado
        return None
