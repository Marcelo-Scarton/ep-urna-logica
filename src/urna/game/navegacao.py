"""Navegação manual no mapa: a mecânica da Fase 3, reaproveitada no passo 4 da Fase 5.

Regras em docs/02-regras.md, seção 3.4: mover com M1–M3, Desfazer pela pilha de estados, aviso
de trecho repetido e detecção de impasse por DFS recursiva.
"""

from __future__ import annotations

from dataclasses import dataclass

from urna.core.busca import BuscaEmProfundidade, ProblemaDoMapa
from urna.core.estado import Estado, Movimento, RegrasDeMovimento
from urna.core.grafo import Grafo
from urna.core.pilha import Pilha
from urna.core.resultado import ResultadoAcao


@dataclass(frozen=True)
class JogadaMapa:
    acao: ResultadoAcao
    movimento: Movimento | None = None
    aviso: str | None = None  # trecho que só consumiu créditos
    impasse: str | None = None
    chegou_agora: bool = False


class NavegacaoNoMapa:
    """Estado atual, histórico de estados (pilha) e verificações a cada movimento."""

    def __init__(self, grafo: Grafo, inicial: Estado, destino: str) -> None:
        self.grafo = grafo
        self.regras = RegrasDeMovimento(grafo)
        self.inicial = inicial
        self.destino = destino
        self.reiniciar()

    def reiniciar(self) -> None:
        self.estado = self.inicial
        self.historico = Pilha()  # estados anteriores; desfazer = voltar ao topo

    # --- Ações -------------------------------------------------------------------------------

    def mover(self, destino: str) -> JogadaMapa:
        if self.chegou:
            return JogadaMapa(ResultadoAcao.recusado("Você já chegou ao destino."))
        if destino not in self.grafo:
            return JogadaMapa(ResultadoAcao.recusado(f"Sistema desconhecido: {destino!r}."))
        movimento = self.regras.mover(self.estado, destino)
        if not movimento.ok:
            return JogadaMapa(movimento.resultado, movimento)

        aviso = self._aviso_de_repeticao(movimento.estado)
        self.historico.push(self.estado)
        self.estado = movimento.estado
        chegou = self.chegou
        return JogadaMapa(
            movimento.resultado,
            movimento,
            aviso=aviso,
            impasse=None if chegou else self.impasse(),
            chegou_agora=chegou,
        )

    def desfazer(self) -> JogadaMapa:
        """Volta ao estado anterior, devolvendo os créditos do movimento."""
        if self.historico.is_empty():
            return JogadaMapa(ResultadoAcao.recusado("Nenhum movimento para desfazer."))
        anterior = self.estado
        self.estado = self.historico.pop()
        nome = self.grafo.vertice(self.estado.posicao).nome
        return JogadaMapa(
            ResultadoAcao.aceito(f"Desfeito: de volta a {nome} ({anterior.creditos} → {self.estado.creditos} créditos).")
        )

    # --- Situação ----------------------------------------------------------------------------

    @property
    def chegou(self) -> bool:
        return self.estado.posicao == self.destino

    @property
    def caminho(self) -> list[str]:
        """Vértices percorridos, da partida até a posição atual."""
        return [e.posicao for e in self.estados_percorridos]

    @property
    def estados_percorridos(self) -> list[Estado]:
        anteriores = list(self.historico)  # do topo para a base
        anteriores.reverse()
        return [*anteriores, self.estado]

    @property
    def creditos_gastos(self) -> int:
        return self.inicial.creditos - self.estado.creditos

    @property
    def portas_liberadas(self) -> frozenset[str]:
        return self.estado.portas_liberadas(self.grafo)

    def existe_rota(self) -> bool:
        """DFS recursiva a partir do estado atual: ainda é possível chegar com os créditos?"""
        problema = ProblemaDoMapa(self.regras, self.estado, self.destino)
        return BuscaEmProfundidade().executar(problema).encontrou

    def impasse(self) -> str | None:
        if self.existe_rota():
            return None
        nome = self.grafo.vertice(self.destino).nome
        return f"Não há mais rota até o {nome} com os créditos restantes. Use Desfazer ou Reinicie a fase."

    # --- Auxiliares --------------------------------------------------------------------------

    def _aviso_de_repeticao(self, novo: Estado) -> str | None:
        """Já esteve neste vértice com as mesmas pistas (e mais créditos) neste percurso?"""
        for anterior in self.estados_percorridos:
            if anterior.posicao == novo.posicao and anterior.pistas == novo.pistas:
                nome = self.grafo.vertice(novo.posicao).nome
                return (
                    f"Você já esteve em {nome} com as mesmas pistas e mais créditos. "
                    "Esse trecho só consumiu créditos."
                )
        return None
