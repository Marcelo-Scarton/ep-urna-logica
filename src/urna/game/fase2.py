"""Fase 2 — A Central de Triagem (regras em docs/02-regras.md, seção "Fase 2").

Evidências fixas do enunciado; a custódia esperada (E2 → E4 → E1 → E6) não está no código,
decorre das regras R1 e R2 aplicadas pela ``Triagem``.
"""

from __future__ import annotations

from urna.core.evidencia import Evidencia
from urna.core.registro import horario_em_segundos
from urna.core.resultado import ResultadoAcao
from urna.game.triagem import JogadaTriagem, Triagem


def evidencias_da_fase2() -> list[Evidencia]:
    """E1–E6 na ordem de chegada (tabela da seção 2.1)."""
    dados = [("E1", 17, 20, True), ("E2", 17, 5, True), ("E3", 17, 9, False),
             ("E4", 17, 12, True), ("E5", 17, 26, False), ("E6", 17, 31, True)]  # fmt: skip
    return [Evidencia(id_, horario_em_segundos(h, m), valida) for id_, h, m, valida in dados]


class Fase2:
    """Estado e regras da Fase 2: uma triagem com selo."""

    def __init__(self) -> None:
        self.triagem = Triagem(evidencias_da_fase2())
        self.selo = False

    def reiniciar(self) -> None:
        self.triagem.reiniciar()
        self.selo = False

    def executar(self, acao: str) -> JogadaTriagem:
        """Executa uma ação pelo nome (ex.: ``aceitar_da_fila``, ``desfazer``)."""
        if acao not in Triagem.ACOES:
            return JogadaTriagem(ResultadoAcao.recusado(f"Ação desconhecida: {acao!r}."))
        jogada = getattr(self.triagem, acao)()
        if jogada.concluida_agora:
            self.selo = True
        return jogada
