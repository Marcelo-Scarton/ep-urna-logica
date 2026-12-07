"""Modo automático (menu "Resolver"): a ÍRIS joga a partida inteira sozinha.

Ninguém escolhe nada: a seed é a da partida em andamento (ou a padrão) e a zona da Fase 5 é
derivada dela. Cada fase é resolvida por **busca**, nunca por uma sequência fixa:

* Fases 1 e 5 (ordenação): BFS sobre as ordenações possíveis (critério × algoritmo); cada
  sucessor é uma cópia do lote depois de uma ordenação que as regras aceitaram.
* Fases 2 e 5 (triagem): BFS sobre as ações da triagem (aceitar, pilha, quarentena); cada
  sucessor é uma cópia da triagem depois de uma ação aceita por R1/R2.
* Fases 3 e 5 (mapa): o solver (BFS e DFS) no mesmo cenário do modo manual.
* Fase 4 (cofre): tenta as chaves de estado da menor para a maior até a exploração não ter
  colisões; depois consulta estados até achar um visitado e um nunca visitado.

As buscas usam a mesma BFS (com o cofre AVL) do mapa. A solução encontrada é então **jogada**
na partida, ação por ação, pelos mesmos métodos do modo manual: cada ação passa pelas mesmas
validações, e o selo só vem se as regras o concederem.
"""

from __future__ import annotations

import copy
import time
from dataclasses import dataclass, field
from itertools import combinations, permutations
from typing import Any

from urna.core.busca import BuscaEmLargura, ProblemaDeBusca, ResultadoExploracao
from urna.core.estado import Estado
from urna.core.gerador import GeradorDeLotes
from urna.core.ordenacao import ORDENADORES
from urna.game.fase4 import Fase4
from urna.game.jogo import Jogo
from urna.game.organizacao import OrganizadorDeLote
from urna.game.solver import Cenario, ComparacaoSolver, Solver
from urna.game.triagem import Triagem

# --- Buscas sobre jogadas ------------------------------------------------------------------------


@dataclass(frozen=True)
class Situacao:
    """Estado da busca: uma cópia da estrutura do jogo, identificada pela sua chave.

    A igualdade usa só a chave, para o cofre reconhecer a mesma situação alcançada por
    caminhos diferentes (repetido) sem comparar objetos inteiros.
    """

    chave: tuple
    estrutura: Any = field(compare=False)
    concluida: bool = field(default=False, compare=False)


class ProblemaDaOrdenacao(ProblemaDeBusca):
    """Ordenações possíveis de um lote: cada ação é "ordenar por (campos) com (algoritmo)".

    A BFS encontra a solução com o menor número de ordenações.
    """

    def __init__(self, organizador: OrganizadorDeLote) -> None:
        self._inicial = self._situacao(self._copiar(organizador))
        campos = list(OrganizadorDeLote.CAMPOS_ORDENAVEIS)
        self.escolhas = [
            (criterio, algoritmo)
            for tamanho in range(1, OrganizadorDeLote.MAX_CRITERIOS + 1)
            for criterio in permutations(campos, tamanho)
            for algoritmo in ORDENADORES
        ]

    @property
    def inicial(self) -> Situacao:
        return self._inicial

    def objetivo(self, situacao: Situacao) -> bool:
        return situacao.concluida

    def sucessores(self, situacao: Situacao) -> list[tuple[str, Situacao]]:
        gerados = []
        for criterio, algoritmo in self.escolhas:
            organizador = self._copiar(situacao.estrutura)
            jogada = organizador.ordenar(criterio, algoritmo)
            if jogada.acao:
                gerados.append(((criterio, algoritmo), self._situacao(organizador, jogada.aprovada)))
        return gerados

    def chave(self, situacao: Situacao) -> tuple:
        return situacao.chave

    @staticmethod
    def _copiar(organizador: OrganizadorDeLote) -> OrganizadorDeLote:
        """Cópia rasa com lista própria: ordenar não altera os registros, só a ordem da lista."""
        copia = copy.copy(organizador)
        copia.lista = list(organizador.lista)
        return copia

    @staticmethod
    def _situacao(organizador: OrganizadorDeLote, concluida: bool = False) -> Situacao:
        ordem = tuple((r.id_registro, r.zona, r.secao, r.timestamp, r.opcao) for r in organizador.lista)
        return Situacao(ordem, organizador, concluida)


class ProblemaDaTriagem(ProblemaDeBusca):
    """Ações da triagem a partir da situação atual (Desfazer fica de fora: a busca já volta atrás)."""

    ACOES = tuple(a for a in Triagem.ACOES if a != "desfazer")

    def __init__(self, triagem: Triagem) -> None:
        self._inicial = self._situacao(copy.deepcopy(triagem))

    @property
    def inicial(self) -> Situacao:
        return self._inicial

    def objetivo(self, situacao: Situacao) -> bool:
        return situacao.estrutura.concluida

    def sucessores(self, situacao: Situacao) -> list[tuple[str, Situacao]]:
        gerados = []
        for acao in self.ACOES:
            triagem = copy.deepcopy(situacao.estrutura)
            if getattr(triagem, acao)().acao:
                gerados.append((acao, self._situacao(triagem)))
        return gerados

    def chave(self, situacao: Situacao) -> tuple:
        return situacao.chave

    @staticmethod
    def _situacao(triagem: Triagem) -> Situacao:
        def ids(estrutura):
            return tuple(e.id_evidencia for e in estrutura)

        chave = (ids(triagem.fila), ids(triagem.pilha), ids(triagem.custodia), ids(triagem.quarentena))
        return Situacao(chave, triagem)


# --- Registro do que a ÍRIS fez -------------------------------------------------------------------


@dataclass
class FaseAutomatica:
    """O que a ÍRIS fez em uma fase: estratégia, buscas executadas, ações jogadas e selo."""

    numero: int
    resumo: str  # técnica em poucas palavras (tabela)
    estrategia: str  # explicação completa
    buscas: list[tuple[str, ResultadoExploracao]] = field(default_factory=list)
    acoes: list[str] = field(default_factory=list)  # mensagens do próprio jogo, em ordem
    selo: bool = False

    @property
    def estados_explorados(self) -> int:
        return sum(b.estados_explorados for _, b in self.buscas)

    @property
    def tempo_ms(self) -> float:
        return sum(b.tempo_ms for _, b in self.buscas)


@dataclass
class PartidaAutomatica:
    seed: int
    zona: int
    jogo: Jogo
    fases: list[FaseAutomatica]
    comparacoes: list[ComparacaoSolver]  # BFS × DFS nos mapas das Fases 3 e 5
    tempo_total_ms: float

    @property
    def concluida(self) -> bool:
        return self.jogo.cofre_aberto


# --- Jogador ---------------------------------------------------------------------------------------

NOMES_DAS_ACOES_DE_TRIAGEM = {
    "aceitar_da_fila": "aceitar da fila na custódia",
    "guardar_na_pilha": "guardar na pilha",
    "aceitar_da_pilha": "aceitar o topo da pilha na custódia",
    "quarentena_da_fila": "enviar da fila à quarentena",
    "quarentena_da_pilha": "enviar o topo da pilha à quarentena",
}


class JogadorAutomatico:
    """Joga uma partida completa com a seed dada, sem nenhuma escolha humana."""

    CODINOME = "ÍRIS (automático)"

    @staticmethod
    def zona_da_seed(seed: int) -> int:
        """A zona da Fase 5 também sai da seed: 1 a 3."""
        return seed % GeradorDeLotes.ZONAS + 1

    def jogar(self, seed: int) -> PartidaAutomatica:
        inicio = time.perf_counter()
        self.jogo = Jogo(seed, self.CODINOME)
        self.comparacoes: list[ComparacaoSolver] = []
        zona = self.zona_da_seed(seed)
        fases = []
        for numero, resolver in enumerate(
            (self._fase1, self._fase2, self._fase3, self._fase4, lambda: self._fase5(zona)), start=1
        ):
            fase = resolver()
            fase.selo = self.jogo.fase_atual.selo
            fases.append(fase)
            if not fase.selo:
                break  # sem selo não há como avançar (mesma regra do modo manual)
            self.jogo.avancar()
        tempo = (time.perf_counter() - inicio) * 1000
        return PartidaAutomatica(seed, zona, self.jogo, fases, self.comparacoes, tempo)

    # --- Fases -------------------------------------------------------------------------------

    def _fase1(self) -> FaseAutomatica:
        fase = FaseAutomatica(
            1, "BFS sobre as ordenações",
            "BFS sobre as ordenações possíveis (critério × algoritmo): a primeira que as regras aprovam "
            "usa o menor número de ordenações.",
        )
        self._ordenar(fase, self.jogo.fase1.organizador, self.jogo.fase1.ordenar)
        return fase

    def _fase2(self) -> FaseAutomatica:
        fase = FaseAutomatica(
            2, "BFS sobre as ações", "BFS sobre as ações da triagem; cada ação passa pelas regras R1 e R2."
        )
        self._triar(fase, self.jogo.fase2.triagem, self.jogo.fase2.executar)
        return fase

    def _fase3(self) -> FaseAutomatica:
        fase = FaseAutomatica(
            3, "BFS e DFS no mapa", "Solver no mapa da Fase 3: BFS (rota mais curta) e DFS; a rota da BFS é jogada."
        )
        self._percorrer(fase, Cenario.mapa_da_fase3(), self.jogo.fase3.mover)
        return fase

    def _fase4(self) -> FaseAutomatica:
        fase4: Fase4 = self.jogo.fase4
        fase = FaseAutomatica(
            4, "Teste de chaves e consultas",
            "Testa as chaves de estado da menor para a maior até a BFS não ter colisões; depois consulta "
            "estados até achar um visitado e um nunca visitado.",
        )
        for tamanho in range(1, len(Fase4.COMPONENTES) + 1):
            for componentes in combinations(Fase4.COMPONENTES, tamanho):
                fase4.explorar(componentes)
                fase4.executar_tudo()
                r = fase4.exploracao
                nomes = ", ".join(Fase4.COMPONENTES[c] for c in componentes)
                fase.buscas.append((f"chave ({nomes})", r))
                situacao = "sem colisões" if fase4.exploracao_bem_sucedida else (
                    f"{r.colisoes} colisões" + ("" if r.encontrou else ", rota não encontrada"))
                fase.acoes.append(f"Chave ({nomes}): {situacao}.")
                if fase4.exploracao_bem_sucedida:
                    self._consultar_cofre(fase, fase4)
                    return fase
        return fase

    def _fase5(self, zona: int) -> FaseAutomatica:
        fase5 = self.jogo.fase5
        fase = FaseAutomatica(
            5, "Fases 1 a 3 encadeadas",
            f"Analisa a zona {zona}; depois as mesmas buscas das Fases 1, 2 e 3, encadeadas, e o "
            "relatório de consistência.",
        )
        fase.acoes.append(fase5.escolher_zona(zona).mensagem)
        if self._ordenar(fase, fase5.organizador, fase5.ordenar) and self._triar(fase, fase5.triagem, fase5.triar):
            self._percorrer(fase, fase5.cenario, fase5.mover)
        if fase5.relatorio:
            fase.acoes.append(f"Relatório: {fase5.relatorio.veredito}.")
        return fase

    # --- Passos reutilizados ------------------------------------------------------------------

    def _ordenar(self, fase: FaseAutomatica, organizador: OrganizadorDeLote, ordenar) -> bool:
        busca = BuscaEmLargura().executar(ProblemaDaOrdenacao(organizador))
        fase.buscas.append(("ordenações", busca))
        if not busca.encontrou:
            fase.acoes.append("Nenhuma sequência de ordenações aprovada pelas regras.")
            return False
        for criterio, algoritmo in busca.acoes:
            jogada = ordenar(criterio, algoritmo)
            nomes = ", ".join(OrganizadorDeLote.CAMPOS_ORDENAVEIS[c] for c in criterio)
            fase.acoes.append(f"Ordenar por ({nomes}) com {algoritmo.capitalize()} Sort: {jogada.ordem.mensagem}")
        return jogada.aprovada

    def _triar(self, fase: FaseAutomatica, triagem: Triagem, executar) -> bool:
        busca = BuscaEmLargura().executar(ProblemaDaTriagem(triagem))
        fase.buscas.append(("triagem", busca))
        if not busca.encontrou:
            fase.acoes.append("Nenhuma sequência de ações da triagem respeita as regras.")
            return False
        for acao in busca.acoes:
            jogada = executar(acao)
            fase.acoes.append(f"{NOMES_DAS_ACOES_DE_TRIAGEM[acao].capitalize()}: {jogada.acao.mensagem}")
        return triagem.concluida

    def _percorrer(self, fase: FaseAutomatica, cenario: Cenario, mover) -> None:
        comparacao = Solver().resolver(cenario)
        self.comparacoes.append(comparacao)
        fase.buscas += [("BFS no mapa", comparacao.bfs), ("DFS no mapa", comparacao.dfs),
                        ("A* no mapa (comparação)", comparacao.aestrela)]
        if not comparacao.bfs.encontrou:
            fase.acoes.append("O solver não encontrou rota válida.")
            return
        for destino in comparacao.bfs.acoes:
            fase.acoes.append(f"Mover para {destino}: {mover(destino).acao.mensagem}")

    @staticmethod
    def _consultar_cofre(fase: FaseAutomatica, fase4: Fase4) -> None:
        """Consulta estados sem pistas, sistema por sistema, até achar um visitado e um não visitado."""
        achou = {True: False, False: False}
        for vertice in fase4.grafo.vertices():
            for creditos in range(fase4.inicial.creditos, -1, -1):
                consulta = fase4.consultar(vertice.id, frozenset(), creditos)
                if achou[consulta.encontrado]:
                    continue
                achou[consulta.encontrado] = True
                resposta = "visitado" if consulta.encontrado else "nunca visitado"
                fase.acoes.append(f"Consulta ao cofre: {_formatar(consulta.estado)} → {resposta}.")
                if fase4.selo:
                    return


def _formatar(estado: Estado) -> str:
    return f"({estado.posicao}, sem pistas, {estado.creditos} créditos)"
