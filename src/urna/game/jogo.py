"""Partida do jogo: as cinco fases e a progressão (docs/01-escopo-e-narrativa.md, seção 5).

* Campanha sequencial, **sem volta**: só se avança com o selo da fase atual; a anterior fica
  concluída e não pode ser reaberta.
* "Reiniciar fase" vale só para a fase atual e remove o selo dela.
* "Reiniciar jogo" volta à Fase 1 sem selos, com a mesma seed ou outra.
"""

from __future__ import annotations

from urna.core.resultado import ResultadoAcao
from urna.game.fase1 import Fase1
from urna.game.fase2 import Fase2
from urna.game.fase3 import Fase3
from urna.game.fase4 import Fase4
from urna.game.fase5 import Fase5


class Jogo:
    """Uma partida, reproduzível pela seed."""

    SEED_PADRAO = 42  # fixa: toda partida tem os mesmos dados (testes, métricas e relatório técnico)
    SELOS = ("Selo da Ordem", "Selo da Custódia", "Selo da Rota", "Selo da Memória", "Selo da Verificação")

    CODINOME_PADRAO = "Sentinela"

    def __init__(self, seed: int = SEED_PADRAO, codinome: str = CODINOME_PADRAO) -> None:
        self.codinome = codinome.strip() or self.CODINOME_PADRAO
        self.reiniciar_jogo(seed)

    def reiniciar_jogo(self, seed: int | None = None) -> None:
        self.seed = self.seed if seed is None else seed
        self.fase1 = Fase1(self.seed)
        self.fase2 = Fase2()
        self.fase3 = Fase3()
        self.fase4 = Fase4()
        self.fase5 = Fase5(self.seed)
        self.numero_fase_atual = 1

    @property
    def fases(self) -> tuple:
        return (self.fase1, self.fase2, self.fase3, self.fase4, self.fase5)

    @property
    def fase_atual(self):
        return self.fases[self.numero_fase_atual - 1]

    @property
    def selos(self) -> list[str]:
        """Selos já conquistados, na ordem das fases."""
        return [nome for nome, fase in zip(self.SELOS, self.fases) if fase.selo]

    @property
    def cofre_aberto(self) -> bool:
        """Fim do jogo: os cinco selos recuperados."""
        return len(self.selos) == len(self.SELOS)

    def avancar(self) -> ResultadoAcao:
        if not self.fase_atual.selo:
            return ResultadoAcao.recusado(
                f"Conquiste o {self.SELOS[self.numero_fase_atual - 1]} antes de avançar."
            )
        if self.numero_fase_atual == len(self.fases):
            return ResultadoAcao.recusado("Esta é a última fase.")
        self.numero_fase_atual += 1
        return ResultadoAcao.aceito(f"Fase {self.numero_fase_atual} liberada.")

    def reiniciar_fase(self) -> None:
        self.fase_atual.reiniciar()
