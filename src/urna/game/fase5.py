"""Fase 5 — A Auditoria Final (regras em docs/02-regras.md, seção "Fase 5").

Pipeline encadeado: lote da zona → organização (Fase 1) e conferência → evidências e triagem
(Fase 2) → mapa com laudos (Fase 3) → solver (BFS × DFS) → relatório de consistência.
O resultado de cada passo alimenta o próximo; nada da sequência esperada está fixo no código.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from urna.core.evidencia import Evidencia
from urna.core.gerador import GeradorDeLotes
from urna.core.mapas import mapa_fase5
from urna.core.ordenacao import MergeSort
from urna.core.registro import Motivo, Registro, Status
from urna.core.resultado import ResultadoAcao
from urna.game.auditoria import ConferenciaDeRegistros
from urna.game.navegacao import JogadaMapa, NavegacaoNoMapa
from urna.game.organizacao import JogadaOrdenacao, OrganizadorDeLote
from urna.game.solver import Cenario, ComparacaoSolver, Solver, custo_minimo
from urna.game.triagem import JogadaTriagem, RegrasDeCustodia, Triagem


class Etapa(Enum):
    LOTE = "Seleção do lote"
    ORGANIZACAO = "Organização"
    TRIAGEM = "Triagem"
    MAPA = "Mapa"
    CONCLUIDA = "Relatório"


@dataclass(frozen=True)
class Relatorio:
    """Relatório de consistência (seção 5.6): conteúdo e verificações C1–C6."""

    zona: int
    seed: int
    total: int
    conferidos: int
    divergentes_por_motivo: dict[Motivo, int]
    totais_por_opcao: dict[int, int]  # só conferidos, na ordem do código, sem ranking
    custodia: list[Evidencia]
    quarentena: list[Evidencia]  # ordenada por horário (Merge Sort)
    caminho: list[str]
    creditos_gastos: int
    laudos: list[str]
    solver: ComparacaoSolver
    verificacoes: dict[str, ResultadoAcao]

    @property
    def consistente(self) -> bool:
        return all(self.verificacoes.values())

    @property
    def veredito(self) -> str:
        return "Trilha consistente" if self.consistente else "Trilha inconsistente"


@dataclass(frozen=True)
class ResumoDoLote:
    """O que o registro de alertas mostra de um lote antes da escolha: o tamanho do desafio."""

    zona: int
    registros: int
    alertas: int  # registros divergentes (viram evidências na triagem)
    secoes_com_laudo: list[int]  # seções com evidência válida: laudos exigidos no mapa
    custo_minimo: int  # travessias da rota mais curta que coleta esses laudos

    @property
    def dificuldade(self) -> str:
        """Pelo número de laudos: cada um é um desvio a planejar no mapa e mais estados na busca."""
        return {1: "básico", 2: "intermediário"}.get(len(self.secoes_com_laudo), "avançado")


class Fase5:
    TAMANHO_LOTE = 10
    TENTATIVAS = 50

    def __init__(self, seed: int) -> None:
        self.seed = seed
        self._lotes: list[ResumoDoLote] | None = None  # calculado na primeira consulta (não muda)
        self.reiniciar()

    def reiniciar(self) -> None:
        self.etapa = Etapa.LOTE
        self.zona: int | None = None
        self.organizador: OrganizadorDeLote | None = None
        self.evidencias: list[Evidencia] = []
        self.triagem: Triagem | None = None
        self.cenario: Cenario | None = None
        self.navegacao: NavegacaoNoMapa | None = None
        self.relatorio: Relatorio | None = None
        self.selo = False

    # --- 1. Seleção do lote ------------------------------------------------------------------

    def lotes_disponiveis(self) -> list[ResumoDoLote]:
        """Os lotes das zonas, do desafio menor para o maior (laudos a coletar, depois zona)."""
        if self._lotes is None:
            resumos = []
            for zona in range(1, GeradorDeLotes.ZONAS + 1):
                evidencias = self._evidencias_de(self._gerar_lote_jogavel(zona))
                secoes = sorted({e.secao for e in evidencias if e.assinatura_valida})
                resumos.append(ResumoDoLote(zona, self.TAMANHO_LOTE, len(evidencias), secoes,
                                            custo_minimo(mapa_fase5(secoes))))
            self._lotes = sorted(resumos, key=lambda r: (len(r.secoes_com_laudo), r.zona))
        return self._lotes

    def escolher_zona(self, zona: int) -> ResultadoAcao:
        if self.etapa is not Etapa.LOTE:
            return ResultadoAcao.recusado("O lote já foi escolhido. Reinicie a fase para trocar.")
        if not 1 <= zona <= GeradorDeLotes.ZONAS:
            return ResultadoAcao.recusado(f"Escolha uma zona de 1 a {GeradorDeLotes.ZONAS}.")
        self.zona = zona
        self.organizador = OrganizadorDeLote(self._gerar_lote_jogavel(zona))
        self.etapa = Etapa.ORGANIZACAO
        return ResultadoAcao.aceito(f"Lote da zona {zona}: {self.TAMANHO_LOTE} registros recuperados.")

    def _gerar_lote_jogavel(self, zona: int) -> list[Registro]:
        """Primeiro lote da seed cuja triagem tem solução com uma pilha (seção 5.1)."""
        gerador = GeradorDeLotes(self.seed)
        for tentativa in range(self.TENTATIVAS):
            lote = gerador.gerar_lote_de_zona(zona, self.TAMANHO_LOTE, tentativa=tentativa)
            if RegrasDeCustodia.e_jogavel(self._evidencias_de(lote)):
                return lote
        raise RuntimeError("Nenhum lote jogável encontrado.")  # não ocorre na prática

    # --- 2. Organização e conferência --------------------------------------------------------

    def ordenar(self, campos: tuple[str, ...], algoritmo: str) -> JogadaOrdenacao:
        if self.etapa is not Etapa.ORGANIZACAO:
            return JogadaOrdenacao(ResultadoAcao.recusado("A organização não está em andamento."))
        jogada = self.organizador.ordenar(campos, algoritmo)
        if jogada.aprovada:
            ConferenciaDeRegistros().conferir(self.organizador.lista)
            self.evidencias = self._evidencias_de(self.organizador.lista)
            self.triagem = Triagem(self.evidencias)
            self.etapa = Etapa.TRIAGEM
        return jogada

    @staticmethod
    def _evidencias_de(registros: list[Registro]) -> list[Evidencia]:
        """Cada registro divergente vira uma evidência, na ordem da lista organizada.

        Para testar a jogabilidade antes da organização, a mesma regra é aplicada à ordem da
        auditoria (zona, seção, horário) e à classificação da conferência.
        """
        ordenados = MergeSort().ordenar(registros, lambda r: (r.zona, r.secao, r.timestamp)).lista
        motivos = ConferenciaDeRegistros().classificar(ordenados)
        divergentes = [(r, m) for r, m in zip(ordenados, motivos) if m is not None]
        return [
            Evidencia(
                id_evidencia=f"E{i}",
                horario_lacre=r.timestamp,
                assinatura_valida=motivo is Motivo.OPCAO_INEXISTENTE,
                id_registro=r.id_registro,
                secao=r.secao,
            )
            for i, (r, motivo) in enumerate(divergentes, start=1)
        ]

    # --- 3. Triagem --------------------------------------------------------------------------

    def triar(self, acao: str) -> JogadaTriagem:
        if self.etapa is not Etapa.TRIAGEM:
            return JogadaTriagem(ResultadoAcao.recusado("A triagem não está em andamento."))
        if acao not in Triagem.ACOES:
            return JogadaTriagem(ResultadoAcao.recusado(f"Ação desconhecida: {acao!r}."))
        jogada = getattr(self.triagem, acao)()
        if jogada.concluida_agora:
            self.cenario = Cenario.mapa_da_fase5(self.secoes_exigidas)
            self.navegacao = NavegacaoNoMapa(self.cenario.grafo, self.cenario.inicial, self.cenario.destino)
            self.etapa = Etapa.MAPA
        return jogada

    @property
    def secoes_exigidas(self) -> list[int]:
        """Seções com evidência na custódia: definem os laudos exigidos no Centro de Validação."""
        return sorted({e.secao for e in self.triagem.custodia})

    # --- 4. Mapa -----------------------------------------------------------------------------

    def mover(self, destino: str) -> JogadaMapa:
        if self.etapa is not Etapa.MAPA:
            return JogadaMapa(ResultadoAcao.recusado("O mapa não está em andamento."))
        jogada = self.navegacao.mover(destino)
        if jogada.chegou_agora:
            self._concluir()
        return jogada

    def desfazer_movimento(self) -> JogadaMapa:
        if self.etapa is not Etapa.MAPA:
            return JogadaMapa(ResultadoAcao.recusado("O mapa não está em andamento."))
        return self.navegacao.desfazer()

    # --- 5 e 6. Solver e relatório -----------------------------------------------------------

    def _concluir(self) -> None:
        self.relatorio = self.gerar_relatorio()
        self.selo = self.relatorio.consistente
        self.etapa = Etapa.CONCLUIDA

    def gerar_relatorio(self) -> Relatorio:
        """Monta o relatório refazendo as verificações do zero, pelas mesmas regras."""
        lista = self.organizador.lista
        conferidos = [r for r in lista if r.status is Status.CONFERIDO]
        divergentes = [r for r in lista if r.status is Status.DIVERGENTE]
        por_motivo = {m: sum(1 for r in divergentes if r.motivo is m) for m in Motivo}
        por_opcao = {o: sum(1 for r in conferidos if r.opcao == o) for o in ConferenciaDeRegistros.OPCOES_VALIDAS}

        custodia, quarentena = list(self.triagem.custodia), list(self.triagem.quarentena)
        return Relatorio(
            zona=self.zona,
            seed=self.seed,
            total=len(lista),
            conferidos=len(conferidos),
            divergentes_por_motivo=por_motivo,
            totais_por_opcao=por_opcao,
            custodia=custodia,
            quarentena=MergeSort().ordenar(quarentena, lambda e: e.horario_lacre).lista,
            caminho=self.navegacao.caminho,
            creditos_gastos=self.navegacao.creditos_gastos,
            laudos=sorted(self.navegacao.estado.pistas),
            solver=Solver().resolver(self.cenario),
            verificacoes=self._verificacoes(lista, conferidos, divergentes, custodia, quarentena),
        )

    def _verificacoes(self, lista, conferidos, divergentes, custodia, quarentena) -> dict[str, ResultadoAcao]:
        auditoria = self.organizador.auditoria
        integridade = auditoria.validar_integridade(self.organizador.lote_original, lista)
        ordem = auditoria.validar_ordem(lista)
        esperada = RegrasDeCustodia.sequencia_esperada(self.evidencias)
        invalidas = {e.id_evidencia for e in self.evidencias if not e.assinatura_valida}
        return {
            "C1": ordem if integridade else integridade,  # V1 e V2: a primeira que falhar
            "C2": ConferenciaDeRegistros().verificar(lista),
            "C3": _comparar("Custódia", custodia, esperada),
            "C4": (
                ResultadoAcao.aceito("Quarentena com todas as evidências inválidas.")
                if {e.id_evidencia for e in quarentena} == invalidas
                else ResultadoAcao.recusado("Quarentena difere das evidências inválidas.")
            ),
            "C5": Solver.validar_rota(self.cenario, self.navegacao.caminho),
            "C6": (
                ResultadoAcao.aceito(f"{len(conferidos)} conferidos + {len(divergentes)} divergentes = {len(lista)}.")
                if len(conferidos) + len(divergentes) == len(lista)
                else ResultadoAcao.recusado("Há registros sem conferência.")
            ),
        }


def _comparar(nome: str, obtida: list[Evidencia], esperada: list[Evidencia]) -> ResultadoAcao:
    ids_obtidos = [e.id_evidencia for e in obtida]
    ids_esperados = [e.id_evidencia for e in esperada]
    if ids_obtidos != ids_esperados:
        return ResultadoAcao.recusado(f"{nome} {ids_obtidos} difere da esperada pelas regras {ids_esperados}.")
    return ResultadoAcao.aceito(f"{nome} com todas as válidas, em ordem de horário: {' → '.join(ids_obtidos)}.")
