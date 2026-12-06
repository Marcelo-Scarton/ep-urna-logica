"""Evidência da trilha de custódia (docs/03-modelo-de-dados.md, seção 2).

Uma classe para as Fases 2 e 5: as regras R1 e R2 usam apenas a assinatura e o horário do lacre.
A evidência é imutável; o que muda é a estrutura que a contém (fila, pilha, custódia, quarentena).
"""

from __future__ import annotations

from dataclasses import dataclass

from urna.core.registro import formatar_horario


@dataclass(frozen=True)
class Evidencia:
    id_evidencia: str
    horario_lacre: int  # segundos desde 00:00
    assinatura_valida: bool
    id_registro: str | None = None  # Fase 5: registro de origem
    secao: int | None = None  # Fase 5: define o laudo exigido no mapa

    @property
    def horario(self) -> str:
        """Horário do lacre: ``HH:MM`` quando não há segundos, como nas evidências da Fase 2."""
        texto = formatar_horario(self.horario_lacre)
        return texto[:5] if texto.endswith(":00") else texto

    @property
    def rotulo(self) -> str:
        """Ex.: ``E2 (17:05)`` ou ``E3 (VR-0042, 17:09:12)``."""
        origem = f"{self.id_registro}, " if self.id_registro else ""
        return f"{self.id_evidencia} ({origem}{self.horario})"
