"""Fase 1 — O Arquivo Embaralhado (regras em docs/02-regras.md, seção "Fase 1").

A mecânica de ordenação e validação fica em ``OrganizadorDeLote``; aqui ficam o lote da fase
(gerado pela seed) e o selo.
"""

from __future__ import annotations

from urna.core.gerador import GeradorDeLotes
from urna.core.registro import Registro, Status
from urna.core.resultado import ResultadoAcao
from urna.game.organizacao import JogadaOrdenacao, OrganizadorDeLote

JogadaFase1 = JogadaOrdenacao


class Fase1:
    """Estado e regras da Fase 1."""

    TAMANHO_LOTE = 15
    CAMPOS_ORDENAVEIS = OrganizadorDeLote.CAMPOS_ORDENAVEIS

    def __init__(self, seed: int, tamanho: int = TAMANHO_LOTE) -> None:
        gerador = GeradorDeLotes(seed)
        self.seed = seed
        self.organizador = OrganizadorDeLote(gerador.embaralhar(gerador.gerar(tamanho)))
        self.reiniciar()

    @property
    def lote_original(self) -> list[Registro]:
        return self.organizador.lote_original

    @property
    def lista(self) -> list[Registro]:
        return self.organizador.lista

    def reiniciar(self) -> None:
        """Volta ao lote embaralhado original, registros pendentes, sem selo."""
        self.organizador.reiniciar()
        for registro in self.lote_original:
            registro.status = Status.PENDENTE
        self.selo = False

    def ordenar(self, campos: tuple[str, ...], algoritmo: str) -> JogadaFase1:
        jogada = self.organizador.ordenar(campos, algoritmo)
        if jogada.aprovada and not self.selo:
            for registro in self.lista:
                registro.status = Status.CONFERIDO
            self.selo = True
            jogada.selo_conquistado_agora = True
        return jogada

    def validar_escolha(self, campos: tuple[str, ...], algoritmo: str) -> ResultadoAcao:
        return self.organizador.validar_escolha(campos, algoritmo)
