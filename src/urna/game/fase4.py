"""Fase 4 — O Cofre dos Estados (regras em docs/02-regras.md, seção "Fase 4").

O jogador monta a chave de estado; a ÍRIS explora o mapa da Fase 3 com BFS, usando o cofre
(AVL) com essa chave. O erro de uma chave incompleta aparece pela consequência: colisões e,
nos piores casos, rota não encontrada. A exploração é calculada de uma vez e exibida passo a
passo ("Próximo passo") ou inteira ("Executar tudo").
"""

from __future__ import annotations

from dataclasses import dataclass

from urna.core.busca import BuscaEmLargura, PassoDeBusca, ProblemaDoMapa, ResultadoExploracao
from urna.core.estado import Estado, RegrasDeMovimento
from urna.core.mapas import CREDITOS_FASE3, DESTINO, ORIGEM, mapa_fase3
from urna.core.resultado import ResultadoAcao


@dataclass(frozen=True)
class ConsultaAoCofre:
    estado: Estado
    encontrado: bool
    caminho: list  # chaves percorridas na AVL


class Fase4:
    """Chave escolhida, exploração da ÍRIS, consultas ao cofre e selo."""

    COMPONENTES = {
        "posicao": "posição",
        "pistas": "pistas coletadas",
        "creditos": "créditos restantes",
        "portas": "portas liberadas",
    }

    def __init__(self) -> None:
        self.grafo = mapa_fase3()
        self.regras = RegrasDeMovimento(self.grafo)
        self.inicial = Estado(ORIGEM, frozenset(), CREDITOS_FASE3)
        self.reiniciar()

    def reiniciar(self) -> None:
        self.componentes: tuple[str, ...] | None = None
        self.exploracao: ResultadoExploracao | None = None
        self.passos_exibidos = 0
        self.consultou_existente = False
        self.consultou_inexistente = False
        self.selo = False

    # --- Exploração --------------------------------------------------------------------------

    def explorar(self, componentes: tuple[str, ...]) -> ResultadoAcao:
        """Monta a chave e executa a BFS da ÍRIS. Cada exploração recomeça com o cofre vazio."""
        if not componentes:
            return ResultadoAcao.recusado("Escolha ao menos um componente para a chave.")
        desconhecidos = [c for c in componentes if c not in self.COMPONENTES]
        if desconhecidos:
            return ResultadoAcao.recusado(f"Componente desconhecido: {desconhecidos[0]!r}.")
        if len(set(componentes)) != len(componentes):
            return ResultadoAcao.recusado("Um componente não pode aparecer duas vezes na chave.")

        self.componentes = tuple(c for c in self.COMPONENTES if c in componentes)  # ordem canônica
        problema = ProblemaDoMapa(self.regras, self.inicial, DESTINO, self.componentes)
        busca = BuscaEmLargura(registrar_eventos=True, registrar_passos=True)
        self.exploracao = busca.executar(problema)
        self.passos_exibidos = 0
        self.consultou_existente = self.consultou_inexistente = False
        return ResultadoAcao.aceito(f"Chave montada: ({', '.join(self.COMPONENTES[c] for c in self.componentes)}).")

    def proximo_passo(self) -> PassoDeBusca | None:
        """Revela a próxima expansão da BFS; ``None`` quando a exploração já terminou."""
        if self.exploracao is None or self.terminou:
            return None
        self.passos_exibidos += 1
        return self.exploracao.passos[self.passos_exibidos - 1]

    def executar_tudo(self) -> None:
        if self.exploracao is not None:
            self.passos_exibidos = len(self.exploracao.passos)

    @property
    def terminou(self) -> bool:
        return self.exploracao is not None and self.passos_exibidos == len(self.exploracao.passos)

    @property
    def exploracao_bem_sucedida(self) -> bool:
        return self.terminou and self.exploracao.encontrou and self.exploracao.colisoes == 0

    def fala_da_iris(self) -> str | None:
        """Conclusão da ÍRIS ao fim da exploração (seção 4.4 das regras)."""
        if not self.terminou:
            return None
        r = self.exploracao
        if not r.encontrou:
            return (
                f"Não encontrei rota. Descartei {r.colisoes} estados que o cofre dizia já conhecer, "
                "mas eram diferentes dos guardados: a chave não distingue situações que permitem "
                "ações diferentes."
            )
        if r.colisoes:
            return (
                f"Encontrei uma rota, mas tive sorte: houve {r.colisoes} colisões. Estados "
                "diferentes receberam a mesma chave, e eu descartei alguns sem explorar."
            )
        fala = (
            f"Rota encontrada com {r.custo} travessias e nenhuma colisão. Guardei {r.cofre.inseridos} "
            f"estados e descartei {r.repetidos} repetidos."
        )
        if "portas" in self.componentes:
            fala += " As portas não acrescentaram distinção: elas são calculadas a partir das pistas."
        return fala + " Agora consulte o cofre: um estado visitado e um nunca visitado."

    # --- Consultas ao cofre (seção 8.3) ------------------------------------------------------

    def consultar(self, posicao: str, pistas: frozenset[str], creditos: int) -> ConsultaAoCofre | ResultadoAcao:
        if not self.exploracao_bem_sucedida:
            return ResultadoAcao.recusado("Consultas ao cofre só depois de uma exploração sem colisões.")
        if posicao not in self.grafo:
            return ResultadoAcao.recusado(f"Sistema desconhecido: {posicao!r}.")
        estado = Estado(posicao, frozenset(pistas), creditos)
        busca = self.exploracao.cofre.buscar(estado.chave(self.componentes, self.grafo))
        if busca.encontrado:
            self.consultou_existente = True
        else:
            self.consultou_inexistente = True
        if self.consultou_existente and self.consultou_inexistente:
            self.selo = True
        return ConsultaAoCofre(estado, busca.encontrado, busca.caminho)
