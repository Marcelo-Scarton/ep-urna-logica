"""Fase 3 — O Mapa das Seções (regras em docs/02-regras.md, seção "Fase 3")."""

from __future__ import annotations

from urna.core.estado import Estado
from urna.core.resultado import ResultadoAcao
from urna.core.mapas import CREDITOS_FASE3, DESTINO, ORIGEM, mapa_fase3
from urna.game.navegacao import JogadaMapa, NavegacaoNoMapa


class Fase3:
    """Navegação manual no mapa da Fase 3 (cenário 1), com selo ao chegar ao destino."""

    def __init__(self) -> None:
        self.navegacao = NavegacaoNoMapa(mapa_fase3(), Estado(ORIGEM, frozenset(), CREDITOS_FASE3), DESTINO)
        self.selo = False

    def reiniciar(self) -> None:
        self.navegacao.reiniciar()
        self.selo = False

    def mover(self, destino: str) -> JogadaMapa:
        jogada = self.navegacao.mover(destino)
        if jogada.chegou_agora:
            self.selo = True
        return jogada

    def desfazer(self) -> JogadaMapa:
        """Depois de chegar ao destino, a fase está concluída e o Desfazer não se aplica."""
        if self.selo:
            return JogadaMapa(ResultadoAcao.recusado("Fase concluída: a rota já foi registrada."))
        return self.navegacao.desfazer()
