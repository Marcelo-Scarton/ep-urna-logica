"""Mapa do jogo como grafo não dirigido, em lista de adjacência (docs/03-modelo-de-dados.md, seção 3).

Este é o grafo **explícito** (o mapa armazenado). O espaço de estados sobre o qual BFS e DFS
buscam é **implícito**: os estados vizinhos são gerados sob demanda por ``RegrasDeMovimento``.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field, replace


class GrafoInvalidoError(ValueError):
    """Montagem inconsistente do mapa: vértice repetido, aresta para vértice inexistente, laço
    ou aresta repetida."""


@dataclass(frozen=True)
class Vertice:
    """Sistema da rede de auditoria.

    ``pista``: coletada ao entrar no vértice. ``exige``: pistas necessárias para entrar (a
    "porta"); vazio quando não há porta.
    """

    id: str
    nome: str
    pista: str | None = None
    exige: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class Aresta:
    """Canal de rede. O custo é sempre 1 no jogo, mas fica guardado para permitir variação."""

    origem: str
    destino: str
    custo: int = 1


class Grafo:
    """Grafo não dirigido em lista de adjacência: cada canal é guardado nos dois sentidos.

    As listas de vizinhos ficam em **ordem alfabética** do destino, o que torna a ordem de
    visita de BFS e DFS reproduzível.
    """

    def __init__(self, descricao_pistas: dict[str, str] | None = None) -> None:
        self._vertices: dict[str, Vertice] = {}
        self._adjacencia: dict[str, list[Aresta]] = {}
        self._descricao_pistas = dict(descricao_pistas or {})

    # --- Montagem ------------------------------------------------------------------------

    def adicionar_vertice(self, vertice: Vertice) -> None:
        if vertice.id in self._vertices:
            raise GrafoInvalidoError(f"Vértice repetido: {vertice.id!r}.")
        self._vertices[vertice.id] = vertice
        self._adjacencia[vertice.id] = []

    def conectar(self, origem: str, destino: str, custo: int = 1) -> None:
        """Cria o canal ``origem``–``destino`` (nos dois sentidos)."""
        for id_vertice in (origem, destino):
            if id_vertice not in self._vertices:
                raise GrafoInvalidoError(f"Canal {origem}–{destino}: vértice inexistente {id_vertice!r}.")
        if origem == destino:
            raise GrafoInvalidoError(f"Canal {origem}–{destino}: um vértice não se liga a si mesmo.")
        if self.tem_canal(origem, destino):
            raise GrafoInvalidoError(f"Canal {origem}–{destino} repetido.")
        if custo < 1:
            raise GrafoInvalidoError(f"Canal {origem}–{destino}: custo deve ser positivo.")
        self._inserir_em_ordem(Aresta(origem, destino, custo))
        self._inserir_em_ordem(Aresta(destino, origem, custo))

    def definir_exigencia(self, id_vertice: str, exige: frozenset[str]) -> None:
        """Troca a porta de um vértice (Fase 5: laudos exigidos dependem da custódia)."""
        self._vertices[id_vertice] = replace(self.vertice(id_vertice), exige=frozenset(exige))

    def _inserir_em_ordem(self, aresta: Aresta) -> None:
        """Insere mantendo a lista de vizinhos em ordem alfabética do destino."""
        vizinhos = self._adjacencia[aresta.origem]
        posicao = 0
        while posicao < len(vizinhos) and vizinhos[posicao].destino < aresta.destino:
            posicao += 1
        vizinhos.insert(posicao, aresta)

    # --- Consulta ------------------------------------------------------------------------

    def vertice(self, id_vertice: str) -> Vertice:
        try:
            return self._vertices[id_vertice]
        except KeyError:
            raise GrafoInvalidoError(f"Vértice inexistente: {id_vertice!r}.") from None

    def vertices(self) -> Iterator[Vertice]:
        return iter(self._vertices.values())

    def arestas(self, id_vertice: str) -> list[Aresta]:
        """Canais que saem de ``id_vertice``, em ordem alfabética do destino."""
        self.vertice(id_vertice)  # valida a existência
        return list(self._adjacencia[id_vertice])

    def vizinhos(self, id_vertice: str) -> list[str]:
        return [a.destino for a in self.arestas(id_vertice)]

    def canal(self, origem: str, destino: str) -> Aresta | None:
        """O canal ``origem``–``destino``, ou ``None`` se não existir. O(grau)."""
        for aresta in self._adjacencia.get(origem, []):
            if aresta.destino == destino:
                return aresta
        return None

    def tem_canal(self, origem: str, destino: str) -> bool:
        return self.canal(origem, destino) is not None

    def descrever_pista(self, pista: str) -> str:
        return self._descricao_pistas.get(pista, pista)

    def __contains__(self, id_vertice: str) -> bool:
        return id_vertice in self._vertices

    @property
    def num_vertices(self) -> int:
        return len(self._vertices)

    @property
    def num_canais(self) -> int:
        """Número de canais (cada um aparece duas vezes na lista de adjacência)."""
        return sum(len(v) for v in self._adjacencia.values()) // 2
