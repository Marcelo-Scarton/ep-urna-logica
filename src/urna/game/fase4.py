"""Fase 4 — O Cofre dos Estados (regras em docs/02-regras.md, seção "Fase 4").

O jogador monta a chave de estado; a ÍRIS explora o mapa da Fase 3 com BFS, usando o cofre
(AVL) com essa chave. O erro de uma chave incompleta aparece pela consequência: colisões e,
nos piores casos, rota não encontrada. A exploração é calculada de uma vez e exibida passo a
passo ("Próximo passo") ou inteira ("Executar tudo"); a cada passo, o cofre (AVL) é reconstituído
como estava naquele momento, para desenhar a árvore crescendo.
"""

from __future__ import annotations

from dataclasses import dataclass

from urna.core.avl import ArvoreAVL, EventoRotacao, Instantaneo
from urna.core.busca import BuscaEmLargura, PassoDeBusca, ProblemaDoMapa, ResultadoExploracao
from urna.core.estado import Estado, RegrasDeMovimento
from urna.core.mapas import AUTENTICACAO, CREDITOS_FASE3, DESTINO, ORIGEM, mapa_fase3
from urna.core.resultado import ResultadoAcao


@dataclass(frozen=True)
class ConsultaAoCofre:
    estado: Estado
    encontrado: bool
    caminho: list  # chaves percorridas na AVL


@dataclass(frozen=True)
class Comparacao:
    """Duas situações reais do mapa que permitem ações diferentes, e a chave de cada uma."""

    a: Estado
    b: Estado
    chave_a: tuple
    chave_b: tuple
    diferenca: str  # por que as duas situações não são a mesma

    @property
    def mesma_chave(self) -> bool:
        return self.chave_a == self.chave_b


@dataclass(frozen=True)
class CofreNoPasso:
    """O cofre como estava depois de ``passo`` expansões, e o que mudou nesse último passo."""

    arvore: Instantaneo | None
    respostas: dict  # chave → Classificacao, para os estados gerados no último passo
    rotacoes: list[EventoRotacao]  # rotações feitas no último passo


class Fase4:
    """Chave escolhida, exploração da ÍRIS, consultas ao cofre e selo."""

    COMPONENTES = {
        "posicao": "posição",
        "pistas": "pistas coletadas",
        "creditos": "créditos restantes",
        "portas": "portas liberadas",
    }

    # Pares de situações que a BFS de fato encontra no mapa (enigma da seção 8.2 do enunciado e o
    # caso dos créditos): cada par só difere em um componente, e esse componente muda as ações.
    SITUACOES_PARECIDAS = (
        (Estado("H", frozenset(), 2), Estado("H", frozenset({AUTENTICACAO}), 2),
         "Com a credencial de autenticação, o Centro de Validação (F) se abre; sem ela, não."),
        (Estado("D", frozenset({AUTENTICACAO}), 3), Estado("D", frozenset({AUTENTICACAO}), 1),
         "Com 3 créditos ainda dá para ir de D até F (D → H → F); com 1, não."),
    )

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

    def _recusar_chave(self, componentes: tuple[str, ...]) -> ResultadoAcao | None:
        if not componentes:
            return ResultadoAcao.recusado("Escolha ao menos um componente para a chave.")
        desconhecidos = [c for c in componentes if c not in self.COMPONENTES]
        if desconhecidos:
            return ResultadoAcao.recusado(f"Componente desconhecido: {desconhecidos[0]!r}.")
        if len(set(componentes)) != len(componentes):
            return ResultadoAcao.recusado("Um componente não pode aparecer duas vezes na chave.")
        return None

    def _em_ordem_canonica(self, componentes: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(c for c in self.COMPONENTES if c in componentes)

    def comparar(self, componentes: tuple[str, ...]) -> list[Comparacao] | ResultadoAcao:
        """Prévia da chave antes de explorar: as chaves que as situações parecidas receberiam."""
        recusa = self._recusar_chave(componentes)
        if recusa is not None:
            return recusa
        ordem = self._em_ordem_canonica(componentes)
        return [Comparacao(a, b, a.chave(ordem, self.grafo), b.chave(ordem, self.grafo), diferenca)
                for a, b, diferenca in self.SITUACOES_PARECIDAS]

    def explorar(self, componentes: tuple[str, ...]) -> ResultadoAcao:
        """Monta a chave e executa a BFS da ÍRIS. Cada exploração recomeça com o cofre vazio."""
        recusa = self._recusar_chave(componentes)
        if recusa is not None:
            return recusa
        self.componentes = self._em_ordem_canonica(componentes)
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

    def cofre_no_passo(self) -> CofreNoPasso | None:
        """Reconstitui a AVL até o passo exibido, inserindo as chaves na mesma ordem da BFS.

        O cofre da exploração só guarda o estado final; refazer as inserções (no máximo algumas
        dezenas, O(n log n)) é mais simples do que guardar uma cópia da árvore a cada passo.
        """
        if self.exploracao is None:
            return None
        arvore = ArvoreAVL(registrar_eventos=True)
        arvore.inserir(self.inicial.chave(self.componentes, self.grafo), self.inicial)
        exibidos = self.exploracao.passos[: self.passos_exibidos]
        for passo in exibidos[:-1]:
            for g in passo.gerados:
                arvore.inserir(g.chave, g.no.estado)
        respostas, rotacoes_antes = {}, len(arvore.eventos)
        if exibidos:
            for g in exibidos[-1].gerados:
                arvore.inserir(g.chave, g.no.estado)
                respostas.setdefault(g.chave, g.classificacao)
        return CofreNoPasso(arvore.instantaneo(), respostas, arvore.eventos[rotacoes_antes:])

    @property
    def objetivos(self) -> list[tuple[str, bool]]:
        """As duas exigências do selo (seção 4.6 das regras), com a situação de cada uma."""
        return [
            ("Explorar o mapa com uma chave que encontre a rota sem nenhuma colisão",
             self.exploracao_bem_sucedida),
            ("Consultar o cofre por um estado visitado e por um estado nunca visitado",
             self.consultou_existente and self.consultou_inexistente),
        ]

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
