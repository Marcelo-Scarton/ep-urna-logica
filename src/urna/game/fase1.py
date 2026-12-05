"""Fase 1 — O Arquivo Embaralhado (regras em docs/02-regras.md, seção "Fase 1").

O jogador monta uma chave de ordenação (até 3 campos) e escolhe o algoritmo. A lista não
volta ao estado embaralhado entre ordenações: cada uma parte do resultado da anterior, o que
torna visível a estabilidade dos algoritmos em ordenações sucessivas. Após cada ordenação,
a auditoria valida integridade (V1) e ordem (V2).
"""

from __future__ import annotations

from dataclasses import dataclass

from urna.core.gerador import GeradorDeLotes
from urna.core.ordenacao import ORDENADORES, ResultadoOrdenacao, chave_por_campos
from urna.core.registro import Registro, Status
from urna.core.resultado import ResultadoAcao
from urna.game.auditoria import AuditoriaDeOrdem


@dataclass
class JogadaFase1:
    """O que o jogador vê após tentar ordenar."""

    acao: ResultadoAcao  # critério e algoritmo foram aceitos?
    ordenacao: ResultadoOrdenacao | None = None
    integridade: ResultadoAcao | None = None  # V1
    ordem: ResultadoAcao | None = None  # V2
    dica: str | None = None  # dica de estabilidade da ÍRIS
    selo_conquistado_agora: bool = False


class Fase1:
    """Estado e regras da Fase 1."""

    TAMANHO_LOTE = 15
    MAX_CRITERIOS = 3
    CAMPOS_ORDENAVEIS = {
        "zona": "zona",
        "secao": "seção",
        "timestamp": "horário",
        "opcao": "opção",
        "id_registro": "identificador",
    }

    def __init__(self, seed: int, tamanho: int = TAMANHO_LOTE) -> None:
        gerador = GeradorDeLotes(seed)
        self.seed = seed
        self.auditoria = AuditoriaDeOrdem()
        self.lote_original: list[Registro] = gerador.embaralhar(gerador.gerar(tamanho))
        self.reiniciar()

    def reiniciar(self) -> None:
        """Volta ao lote embaralhado original, registros pendentes, sem selo."""
        self.lista: list[Registro] = list(self.lote_original)
        for registro in self.lote_original:
            registro.status = Status.PENDENTE
        self.selo = False
        self._ordenacoes = 0
        self._usou_instavel = False

    def ordenar(self, campos: tuple[str, ...], algoritmo: str) -> JogadaFase1:
        """Ordena a lista atual pela chave montada pelo jogador e valida o resultado."""
        escolha = self.validar_escolha(campos, algoritmo)
        if not escolha:
            return JogadaFase1(acao=escolha)

        ordenador = ORDENADORES[algoritmo]
        resultado = ordenador.ordenar(self.lista, chave_por_campos(*campos))
        self.lista = resultado.lista
        self._ordenacoes += 1
        self._usou_instavel |= not ordenador.estavel

        integridade = self.auditoria.validar_integridade(self.lote_original, self.lista)
        ordem = self.auditoria.validar_ordem(self.lista)
        dica = None if ordem else self._dica_estabilidade(campos)
        conquistou = bool(integridade and ordem and not self.selo)
        if conquistou:
            self._conceder_selo()

        return JogadaFase1(
            acao=ResultadoAcao.aceito(),
            ordenacao=resultado,
            integridade=integridade,
            ordem=ordem,
            dica=dica,
            selo_conquistado_agora=conquistou,
        )

    def validar_escolha(self, campos: tuple[str, ...], algoritmo: str) -> ResultadoAcao:
        """Critério com 1 a 3 campos ordenáveis, sem repetição, e algoritmo conhecido."""
        if not 1 <= len(campos) <= self.MAX_CRITERIOS:
            return ResultadoAcao.recusado(f"Escolha de 1 a {self.MAX_CRITERIOS} critérios de ordenação.")
        invalidos = [c for c in campos if c not in self.CAMPOS_ORDENAVEIS]
        if invalidos:
            return ResultadoAcao.recusado(f"Campo não ordenável: {invalidos[0]!r}.")
        if len(set(campos)) != len(campos):
            return ResultadoAcao.recusado("Um mesmo campo não pode aparecer duas vezes no critério.")
        if algoritmo not in ORDENADORES:
            return ResultadoAcao.recusado(f"Algoritmo desconhecido: {algoritmo!r}.")
        return ResultadoAcao.aceito()

    def _conceder_selo(self) -> None:
        for registro in self.lista:
            registro.status = Status.CONFERIDO
        self.selo = True

    def _dica_estabilidade(self, campos: tuple[str, ...]) -> str | None:
        """Dica da ÍRIS quando a falha pode vir da instabilidade em passadas sucessivas.

        Condições: houve mais de uma ordenação desde o início da fase, algum algoritmo
        instável foi usado e o primeiro par fora de ordem empatou na chave da última
        ordenação (ou seja, a ordem entre eles dependia de uma passada anterior). Sem isso,
        o problema é o critério, e a mensagem de V2 já basta.
        """
        if self._ordenacoes < 2 or not self._usou_instavel:
            return None
        indice = self.auditoria.primeiro_par_fora_de_ordem(self.lista)
        a, b = self.lista[indice], self.lista[indice + 1]
        ultima_chave = chave_por_campos(*campos)
        if ultima_chave(a) != ultima_chave(b):
            return None
        nomes = ", ".join(self.CAMPOS_ORDENAVEIS[c] for c in campos)
        return (
            f"Esses registros empataram na última ordenação ({nomes}), então a ordem entre eles "
            "dependia das passadas anteriores. Em ordenações sucessivas, só algoritmos estáveis "
            "preservam essa ordem — e o Quick Sort não é estável."
        )
