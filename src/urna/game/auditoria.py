"""Regras de conferência de lotes da auditoria (V1 e V2 — docs/02-regras.md, seção 1.4).

Usada pela Fase 1 e reaproveitada pela Fase 5 (verificação C1 do relatório final).
"""

from __future__ import annotations

from urna.core.ordenacao import chave_por_campos
from urna.core.registro import Registro
from urna.core.resultado import ResultadoAcao


class AuditoriaDeOrdem:
    """Valida se um lote ordenado preserva os registros e respeita a ordem da auditoria."""

    CAMPOS = ("zona", "secao", "timestamp")

    def __init__(self) -> None:
        self.chave = chave_por_campos(*self.CAMPOS)

    def validar_integridade(self, original: list[Registro], lista: list[Registro]) -> ResultadoAcao:
        """V1: mesma quantidade e mesmos identificadores, sem repetição."""
        ids = [r.id_registro for r in lista]
        if len(lista) != len(original) or set(ids) != {r.id_registro for r in original}:
            return ResultadoAcao.recusado(
                f"Integridade violada: esperados {len(original)} registros, há {len(lista)}."
            )
        if len(set(ids)) != len(ids):
            return ResultadoAcao.recusado("Integridade violada: há registros duplicados.")
        return ResultadoAcao.aceito(f"{len(lista)} de {len(original)} registros preservados.")

    def validar_ordem(self, lista: list[Registro]) -> ResultadoAcao:
        """V2: ``(zona, secao, timestamp)`` estritamente crescente."""
        indice = self.primeiro_par_fora_de_ordem(lista)
        if indice is None:
            return ResultadoAcao.aceito("Lote aceito pela auditoria.")
        return ResultadoAcao.recusado(self._explicar_par(indice + 1, lista[indice], lista[indice + 1]))

    def primeiro_par_fora_de_ordem(self, lista: list[Registro]) -> int | None:
        """Índice ``i`` do primeiro par (i, i+1) fora de ordem, ou ``None`` se estiver em ordem."""
        for i in range(len(lista) - 1):
            if not self.chave(lista[i]) < self.chave(lista[i + 1]):
                return i
        return None

    @staticmethod
    def _explicar_par(posicao: int, a: Registro, b: Registro) -> str:
        """Mensagem do par fora de ordem, indicando o campo responsável (posições a partir de 1)."""
        inicio = f"Lote recusado. Posições {posicao} e {posicao + 1}"
        if a.zona != b.zona:
            return f"{inicio}: a zona {a.zona} aparece antes da zona {b.zona}."
        if a.secao != b.secao:
            return (
                f"{inicio}: ambos na zona {a.zona}, mas a seção {a.secao} "
                f"aparece antes da seção {b.secao}."
            )
        return (
            f"{inicio}: ambos na zona {a.zona}, seção {a.secao}, "
            f"mas {a.horario} aparece antes de {b.horario}."
        )
