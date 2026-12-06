"""Regras de conferência de lotes da auditoria (V1 e V2 — docs/02-regras.md, seção 1.4).

Usada pela Fase 1 e reaproveitada pela Fase 5 (verificação C1 do relatório final).
"""

from __future__ import annotations

from urna.core.ordenacao import chave_por_campos
from urna.core.registro import Motivo, Registro, Status
from urna.core.resultado import ResultadoAcao


class AuditoriaDeOrdem:
    """Valida se um lote ordenado preserva os registros e respeita a ordem da auditoria."""

    CAMPOS = ("zona", "secao", "timestamp")

    def __init__(self) -> None:
        self.chave = chave_por_campos(*self.CAMPOS)

    def validar_integridade(self, original: list[Registro], lista: list[Registro]) -> ResultadoAcao:
        """V1: exatamente os mesmos registros, nem perdidos nem duplicados.

        Compara a contagem de cada identificador, e não só o conjunto: na Fase 5 o lote tem
        uma duplicata legítima (a cópia reenviada pela falha), que precisa ser preservada.
        """
        esperado, obtido = _contar_ids(original), _contar_ids(lista)
        if esperado != obtido:
            if any(obtido[i] > esperado.get(i, 0) for i in obtido):
                return ResultadoAcao.recusado("Integridade violada: há registros duplicados.")
            return ResultadoAcao.recusado(
                f"Integridade violada: esperados {len(original)} registros, há {len(lista)}."
            )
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


class ConferenciaDeRegistros:
    """Conferência do domínio (Fase 5, seção 5.1 das regras): marca cada registro como
    ``CONFERIDO`` ou ``DIVERGENTE``, com o motivo.

    * Identificador duplicado: entre registros com o mesmo identificador, o de menor horário é
      o autêntico; os demais são cópias reenviadas pela falha.
    * Opção inexistente: opção fora de 1–5.
    """

    OPCOES_VALIDAS = range(1, 6)

    def classificar(self, registros: list[Registro]) -> list[Motivo | None]:
        """Motivo de divergência de cada registro (``None`` se correto), sem alterá-los."""
        primeiro_horario: dict[str, int] = {}
        for r in registros:
            primeiro_horario[r.id_registro] = min(r.timestamp, primeiro_horario.get(r.id_registro, r.timestamp))
        motivos = []
        for r in registros:
            if r.timestamp != primeiro_horario[r.id_registro]:
                motivos.append(Motivo.ID_DUPLICADO)
            elif r.opcao not in self.OPCOES_VALIDAS:
                motivos.append(Motivo.OPCAO_INEXISTENTE)
            else:
                motivos.append(None)
        return motivos

    def conferir(self, registros: list[Registro]) -> None:
        for registro, motivo in zip(registros, self.classificar(registros)):
            registro.status = Status.DIVERGENTE if motivo else Status.CONFERIDO
            registro.motivo = motivo

    def verificar(self, registros: list[Registro]) -> ResultadoAcao:
        """C2: cada registro marcado exatamente como a conferência refeita do zero indica."""
        for registro, motivo in zip(registros, self.classificar(registros)):
            esperado = Status.DIVERGENTE if motivo else Status.CONFERIDO
            if registro.status is not esperado or registro.motivo is not motivo:
                return ResultadoAcao.recusado(
                    f"{registro.id_registro} está {registro.status.value}, mas deveria estar {esperado.value}."
                )
        return ResultadoAcao.aceito("Divergências marcadas corretamente; nenhum registro correto marcado.")


def _contar_ids(registros: list[Registro]) -> dict[str, int]:
    contagem: dict[str, int] = {}
    for registro in registros:
        contagem[registro.id_registro] = contagem.get(registro.id_registro, 0) + 1
    return contagem
