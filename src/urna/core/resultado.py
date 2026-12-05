"""Resultado de ação: formato único para todas as validações do jogo.

Atende à seção 6.3 do enunciado: as regras são verificadas por funções que retornam
verdadeiro/falso e uma mensagem explicativa.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ResultadoAcao:
    """Resultado de uma ação ou verificação: aceita (``ok``) ou recusada, com mensagem."""

    ok: bool
    mensagem: str

    @classmethod
    def aceito(cls, mensagem: str = "") -> ResultadoAcao:
        return cls(True, mensagem)

    @classmethod
    def recusado(cls, mensagem: str) -> ResultadoAcao:
        return cls(False, mensagem)

    def __bool__(self) -> bool:
        return self.ok
