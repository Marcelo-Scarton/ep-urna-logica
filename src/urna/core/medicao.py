"""Medição de desempenho das ordenações (Fase 1, seção 1.2 das regras; seção 15.1 do enunciado).

Para cada tamanho de lote, os três algoritmos recebem **o mesmo** vetor embaralhado (mesma
seed), para a comparação ser justa. O tempo é a média de várias repetições, pois varia entre
execuções; comparações e movimentações são determinísticas e medidas uma vez.
"""

from __future__ import annotations

import math
import platform
from dataclasses import dataclass

from urna.core.gerador import GeradorDeLotes
from urna.core.ordenacao import ORDENADORES, chave_por_campos


@dataclass(frozen=True)
class LinhaMedicao:
    """Resultado de um algoritmo em um tamanho de lote."""

    tamanho: int
    algoritmo: str
    tempo_medio_ms: float
    tempo_min_ms: float
    tempo_max_ms: float
    comparacoes: int
    movimentacoes: int

    @property
    def previsao_comparacoes(self) -> int:
        """Ordem de grandeza teórica: n(n−1)/2 no Bubble (pior caso); n·log₂n nos demais."""
        n = self.tamanho
        if self.algoritmo == "bubble":
            return n * (n - 1) // 2
        return round(n * math.log2(n)) if n > 1 else 0


class MedidorDeDesempenho:
    """Executa os algoritmos de ordenação em lotes de tamanhos diferentes e mede o trabalho."""

    TAMANHOS = (100, 500, 2_000)
    REPETICOES = 5
    CHAVE = ("zona", "secao", "timestamp")

    def __init__(self, seed: int, tamanhos: tuple[int, ...] = TAMANHOS, repeticoes: int = REPETICOES) -> None:
        if repeticoes < 1:
            raise ValueError("É preciso ao menos uma repetição.")
        self.seed = seed
        self.tamanhos = tamanhos
        self.repeticoes = repeticoes

    def medir(self) -> list[LinhaMedicao]:
        """Mede todos os algoritmos em todos os tamanhos."""
        chave = chave_por_campos(*self.CHAVE)
        linhas = []
        for tamanho in self.tamanhos:
            gerador = GeradorDeLotes(self.seed)
            lote = gerador.embaralhar(gerador.gerar(tamanho))
            for ordenador in ORDENADORES.values():
                execucoes = [ordenador.ordenar(lote, chave) for _ in range(self.repeticoes)]
                tempos = [e.tempo_ms for e in execucoes]
                linhas.append(
                    LinhaMedicao(
                        tamanho=tamanho,
                        algoritmo=ordenador.nome,
                        tempo_medio_ms=sum(tempos) / len(tempos),
                        tempo_min_ms=min(tempos),
                        tempo_max_ms=max(tempos),
                        comparacoes=execucoes[0].comparacoes,
                        movimentacoes=execucoes[0].movimentacoes,
                    )
                )
        return linhas

    @staticmethod
    def ambiente() -> str:
        """Ambiente de execução, que deve acompanhar os tempos (seção 15.1)."""
        return (
            f"Python {platform.python_version()} · {platform.system()} {platform.release()} · "
            f"{platform.machine()} · {platform.processor() or 'processador não identificado'}"
        )
