"""Registro de votação fictício (Etapa 3, seção 1 do modelo de dados).

A validação acontece em dois níveis:

* **Criação** (aqui): apenas o *formato* dos dados — tipos, padrão do identificador e
  horário possível. Um registro malformado é rejeitado com ``ValueError``.
* **Conferência da auditoria** (camada ``game``): as *regras do domínio*, como opção fora
  de 1–5 ou identificador duplicado no lote. O registro existe e é marcado ``DIVERGENTE``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum

PADRAO_ID = re.compile(r"^VR-\d{4}$")
SEGUNDOS_POR_DIA = 24 * 60 * 60


class Status(Enum):
    """Situação de um registro na auditoria."""

    PENDENTE = "PENDENTE"
    CONFERIDO = "CONFERIDO"
    DIVERGENTE = "DIVERGENTE"


class Motivo(Enum):
    """Por que um registro foi marcado como divergente (campo extra, ver seção 5.1)."""

    ID_DUPLICADO = "ID_DUPLICADO"
    OPCAO_INEXISTENTE = "OPCAO_INEXISTENTE"


def formatar_horario(segundos: int) -> str:
    """Converte segundos desde 00:00 para ``HH:MM:SS``."""
    horas, resto = divmod(segundos, 3600)
    minutos, segs = divmod(resto, 60)
    return f"{horas:02d}:{minutos:02d}:{segs:02d}"


def horario_em_segundos(horas: int, minutos: int = 0, segundos: int = 0) -> int:
    """Converte um horário para segundos desde 00:00."""
    return horas * 3600 + minutos * 60 + segundos


@dataclass
class Registro:
    """Um registro de votação fictício.

    Os campos de dados não devem mudar após a criação; apenas ``status`` e ``motivo``
    são alterados pela conferência da auditoria.
    """

    id_registro: str
    zona: int
    secao: int
    opcao: int
    timestamp: int
    status: Status = Status.PENDENTE
    motivo: Motivo | None = field(default=None)

    def __post_init__(self) -> None:
        if not isinstance(self.id_registro, str) or not PADRAO_ID.match(self.id_registro):
            raise ValueError(
                f"Identificador inválido: {self.id_registro!r} (esperado 'VR-' + 4 dígitos)."
            )
        for nome in ("zona", "secao"):
            valor = getattr(self, nome)
            if not _inteiro(valor) or valor < 1:
                raise ValueError(f"{nome} deve ser um inteiro positivo, recebido {valor!r}.")
        # A faixa válida da opção (1–5) é uma regra do domínio, verificada na conferência.
        if not _inteiro(self.opcao):
            raise ValueError(f"opcao deve ser um inteiro, recebido {self.opcao!r}.")
        if not _inteiro(self.timestamp) or not 0 <= self.timestamp < SEGUNDOS_POR_DIA:
            raise ValueError(
                f"timestamp deve estar entre 0 e {SEGUNDOS_POR_DIA - 1}, "
                f"recebido {self.timestamp!r}."
            )
        if not isinstance(self.status, Status):
            raise ValueError(f"status inválido: {self.status!r}.")
        if self.motivo is not None and self.status is not Status.DIVERGENTE:
            raise ValueError("motivo só pode ser preenchido quando o status é DIVERGENTE.")

    @property
    def horario(self) -> str:
        """Horário de processamento no formato ``HH:MM:SS``."""
        return formatar_horario(self.timestamp)


def _inteiro(valor: object) -> bool:
    """``True`` para inteiros, excluindo ``bool`` (que em Python é subclasse de ``int``)."""
    return isinstance(valor, int) and not isinstance(valor, bool)
