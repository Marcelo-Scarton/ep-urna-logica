"""Modo automático (solver): BFS, DFS e A* no mesmo cenário (docs/02-regras.md, seções 5.4 e 5.5;
A* é o bônus de heurísticas da seção 18 do enunciado).

Usado pelo modo automático (menu "Resolver") e pelo final da Fase 5, com o mesmo código e as mesmas regras do
modo manual (``RegrasDeMovimento``).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from urna.core.busca import (
    BuscaAEstrela,
    BuscaEmLargura,
    BuscaEmProfundidade,
    ProblemaDoMapa,
    ResultadoExploracao,
)
from urna.core.estado import Estado, RegrasDeMovimento
from urna.core.grafo import Grafo
from urna.core.mapas import CREDITOS_FASE3, DESTINO, ORIGEM, mapa_fase3, mapa_fase5
from urna.core.ordenacao import MergeSort
from urna.core.resultado import ResultadoAcao


@dataclass(frozen=True)
class Cenario:
    nome: str
    grafo: Grafo
    inicial: Estado
    destino: str = DESTINO
    secoes: tuple[int, ...] = ()  # laudos exigidos (cenário 2); vazio no cenário 1

    @property
    def regras(self) -> RegrasDeMovimento:
        return RegrasDeMovimento(self.grafo)

    def problema(self) -> ProblemaDoMapa:
        return ProblemaDoMapa(self.regras, self.inicial, self.destino)

    @classmethod
    def mapa_da_fase3(cls) -> Cenario:
        """Cenário 1: 8 vértices, 10 canais, 6 créditos."""
        return cls("Cenário 1 (mapa da Fase 3)", mapa_fase3(), Estado(ORIGEM, frozenset(), CREDITOS_FASE3))

    @classmethod
    def mapa_da_fase5(cls, secoes_exigidas: Iterable[int]) -> Cenario:
        """Cenário 2: 12 vértices, 16 canais; créditos = custo mínimo (BFS) + folga."""
        secoes = sorted(set(secoes_exigidas))
        grafo = mapa_fase5(secoes)
        creditos = custo_minimo(grafo) + Solver.FOLGA_DE_CREDITOS
        nome = f"Cenário 2 (seções {', '.join(map(str, secoes))})"
        return cls(nome, grafo, Estado(ORIGEM, frozenset(), creditos), secoes=tuple(secoes))

    @classmethod
    def pelas_secoes(cls, secoes: Iterable[int]) -> Cenario:
        """Cenário 1 sem seções; cenário 2 com elas. Basta ``secoes`` para recriar um cenário."""
        secoes = tuple(secoes)
        return cls.mapa_da_fase5(secoes) if secoes else cls.mapa_da_fase3()


def custo_minimo(grafo: Grafo) -> int:
    """Custo da rota válida mais curta, por BFS com créditos de sobra (um por canal e vértice)."""
    folgado = Estado(ORIGEM, frozenset(), grafo.num_vertices * grafo.num_canais)
    resultado = BuscaEmLargura().executar(ProblemaDoMapa(RegrasDeMovimento(grafo), folgado, DESTINO))
    if not resultado.encontrou:
        raise ValueError("O mapa não tem rota válida até o destino.")
    return resultado.custo


@dataclass(frozen=True)
class ComparacaoSolver:
    cenario: Cenario
    bfs: ResultadoExploracao
    dfs: ResultadoExploracao
    aestrela: ResultadoExploracao  # heurística, comparada com as buscas obrigatórias

    @property
    def resultados(self) -> list[ResultadoExploracao]:
        return [self.bfs, self.dfs, self.aestrela]

    def por_estados_explorados(self) -> list[ResultadoExploracao]:
        """Tabela do relatório ordenada pelo Merge Sort próprio (seção 9.3)."""
        return MergeSort().ordenar(self.resultados, lambda r: r.estados_explorados).lista


class Solver:
    FOLGA_DE_CREDITOS = 2

    def resolver(self, cenario: Cenario) -> ComparacaoSolver:
        bfs = BuscaEmLargura().executar(cenario.problema())
        dfs = BuscaEmProfundidade().executar(cenario.problema())
        aestrela = BuscaAEstrela().executar(cenario.problema())
        return ComparacaoSolver(cenario, bfs, dfs, aestrela)

    @staticmethod
    def validar_rota(cenario: Cenario, caminho: list[str]) -> ResultadoAcao:
        """Refaz a rota movimento a movimento pelas regras (C5). ``caminho`` inclui a partida."""
        if not caminho or caminho[0] != cenario.inicial.posicao:
            return ResultadoAcao.recusado("A rota deve começar na Central de Auditoria.")
        final, recusa = cenario.regras.percorrer(cenario.inicial, caminho[1:])
        if recusa is not None:
            return ResultadoAcao.recusado(f"Rota inválida: {recusa.resultado.mensagem}")
        if final.posicao != cenario.destino:
            return ResultadoAcao.recusado("A rota não termina no Centro de Validação.")
        gasto = cenario.inicial.creditos - final.creditos
        return ResultadoAcao.aceito(f"Rota válida: {len(caminho) - 1} travessias, {gasto} créditos.")
