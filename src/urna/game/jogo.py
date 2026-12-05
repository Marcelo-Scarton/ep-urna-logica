"""Partida do jogo: agrupa as fases e o progresso do jogador.

No protótipo (Etapa 4) existe apenas a Fase 1; as demais fases serão acrescentadas aqui.
"""

from __future__ import annotations

from urna.game.fase1 import Fase1


class Jogo:
    """Uma partida, reproduzível pela seed."""

    SEED_PADRAO = 42

    def __init__(self, seed: int = SEED_PADRAO) -> None:
        self.seed = seed
        self.fase1 = Fase1(seed)

    @property
    def selos(self) -> list[str]:
        """Selos já conquistados, na ordem das fases."""
        return ["Selo da Ordem"] if self.fase1.selo else []
