"""BFS, DFS e A* sobre um problema de busca genérico (seções 7.2, 9.2 e 18 do enunciado).

O mesmo código de busca serve a dois tipos de problema:

* ``ProblemaNoGrafo``: percorre os **vértices** de um grafo, sem regras de jogo. É o "grafo
  pequeno conhecido" da Etapa 8 do roteiro, para conferir a ordem de visita.
* ``ProblemaDoMapa``: percorre o **espaço de estados** (posição, pistas, créditos), um grafo
  implícito cujos vizinhos são gerados por ``RegrasDeMovimento`` — as mesmas regras do modo
  manual.

Controle de visitados: o cofre de estados (AVL). Cada estado é registrado ao ser **descoberto**
(BFS: ao entrar na fila; DFS: ao entrar na recursão), pela sua chave; só estados novos seguem.
Assim, nenhum estado é enfileirado ou visitado duas vezes.

O A* (bônus da seção 18) usa o mesmo controle: no mapa, os créditos fazem parte do estado, então um
estado só pode ser alcançado com um único custo (créditos iniciais − créditos restantes) e
registrá-lo ao ser descoberto não descarta nenhum caminho mais barato até ele.
"""

from __future__ import annotations

import math
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Hashable

from urna.core.cofre import Classificacao, CofreDeEstados
from urna.core.estado import Estado, RegrasDeMovimento
from urna.core.fila import Fila
from urna.core.fila_prioridade import FilaDePrioridade
from urna.core.grafo import Grafo

# --- Problemas de busca ------------------------------------------------------------------------


class ProblemaDeBusca(ABC):
    """O que a busca precisa saber: de onde parte, onde chega, como avança e como identificar
    um estado já visto."""

    @property
    @abstractmethod
    def inicial(self) -> Any: ...

    @abstractmethod
    def objetivo(self, estado: Any) -> bool: ...

    @abstractmethod
    def sucessores(self, estado: Any) -> list[tuple[str, Any]]:
        """Pares (ação, próximo estado) em ordem determinística."""

    @abstractmethod
    def chave(self, estado: Any) -> Hashable:
        """Identificação do estado no controle de visitados."""

    def estimativa(self, estado: Any) -> float:
        """Heurística do A*: quanto ainda falta, no mínimo, até o objetivo. Nunca superestima.
        Sem informação, 0 (o A* se comporta como uma busca por custo uniforme)."""
        return 0


class ProblemaNoGrafo(ProblemaDeBusca):
    """Percurso simples de vértices: o estado é o próprio id do vértice."""

    def __init__(self, grafo: Grafo, origem: str, destino: str | None = None) -> None:
        self.grafo = grafo
        self._origem = origem
        self.destino = destino  # None: percorre tudo o que for alcançável

    @property
    def inicial(self) -> str:
        return self._origem

    def objetivo(self, estado: str) -> bool:
        return estado == self.destino

    def sucessores(self, estado: str) -> list[tuple[str, str]]:
        return [(vizinho, vizinho) for vizinho in self.grafo.vizinhos(estado)]

    def chave(self, estado: str) -> str:
        return estado


class ProblemaDoMapa(ProblemaDeBusca):
    """Busca no espaço de estados do jogo, com as regras M1–M3.

    ``componentes_chave``: componentes do estado usados na chave do cofre. O padrão é a chave
    completa; a Fase 4 permite escolher outros, para o jogador ver as colisões.
    """

    def __init__(
        self,
        regras: RegrasDeMovimento,
        inicial: Estado,
        destino: str,
        componentes_chave: tuple[str, ...] = Estado.COMPONENTES_CHAVE,
    ) -> None:
        self.regras = regras
        self._inicial = inicial
        self.destino = destino
        self.componentes_chave = componentes_chave
        self._distancias: dict[str, dict[str, int]] = {}  # origem → canais até cada vértice (A*)

    @property
    def inicial(self) -> Estado:
        return self._inicial

    def objetivo(self, estado: Estado) -> bool:
        # A porta do destino já impede a entrada sem as pistas exigidas (regra M2).
        return estado.posicao == self.destino

    def sucessores(self, estado: Estado) -> list[tuple[str, Estado]]:
        return self.regras.sucessores(estado)

    def chave(self, estado: Estado) -> tuple:
        return estado.chave(self.componentes_chave, self.regras.grafo)

    def estimativa(self, estado: Estado) -> float:
        """Menor número de canais ainda necessário, ignorando créditos e as portas do caminho.

        Sem pistas pendentes, é a distância até o destino. Com pistas exigidas pelo destino ainda
        não coletadas, é preciso passar por cada uma: vale o maior "ir até a pista e dela ao
        destino". Como o caminho real cumpre as mesmas passagens com mais restrições, ele nunca é
        mais curto que essa estimativa (a heurística é admissível e a rota do A* é a mínima).
        """
        grafo, posicao = self.regras.grafo, estado.posicao
        faltam = grafo.vertice(self.destino).exige - estado.pistas
        termos = [self._distancia(posicao, self.destino)]
        for pista in faltam:
            locais = [v.id for v in grafo.vertices() if v.pista == pista]
            termos.append(min((self._distancia(posicao, local) + self._distancia(local, self.destino)
                               for local in locais), default=math.inf))
        return max(termos)

    def _distancia(self, origem: str, destino: str) -> float:
        """Canais entre dois vértices (BFS própria no grafo, calculada uma vez por origem)."""
        if origem not in self._distancias:
            percurso = BuscaEmLargura().executar(ProblemaNoGrafo(self.regras.grafo, origem))
            self._distancias[origem] = {no.estado: no.profundidade for no in percurso.arvore}
        return self._distancias[origem].get(destino, math.inf)


# --- Árvore de busca e resultado -----------------------------------------------------------------


@dataclass(frozen=True)
class NoDeBusca:
    """Nó da árvore de busca (seção 9.2): o estado, quem o gerou e com qual ação."""

    estado: Any
    pai: NoDeBusca | None = None
    acao: str | None = None
    profundidade: int = 0

    def filho(self, acao: str, estado: Any) -> NoDeBusca:
        return NoDeBusca(estado, self, acao, self.profundidade + 1)

    def caminho(self) -> list[tuple[str | None, Any]]:
        """Pares (ação, estado) da raiz até este nó, seguindo os ponteiros ``pai``."""
        passos = []
        no: NoDeBusca | None = self
        while no is not None:
            passos.append((no.acao, no.estado))
            no = no.pai
        passos.reverse()
        return passos


@dataclass(frozen=True)
class Geracao:
    """Um estado gerado durante uma expansão, com a chave usada e o que o cofre respondeu."""

    no: NoDeBusca
    chave: Hashable
    classificacao: Classificacao


@dataclass
class PassoDeBusca:
    """Uma expansão: o nó retirado da fronteira, o que ele gerou e a fronteira em seguida.

    ``descobertos``: tamanho da árvore de busca ao fim do passo (antes da próxima expansão); a
    árvore até o passo é ``arvore[:descobertos]``. Na DFS, um filho descoberto ao voltar
    (backtracking) conta no passo anterior à sua expansão.
    """

    no: NoDeBusca
    gerados: list[Geracao] = field(default_factory=list)
    fronteira: list[Any] = field(default_factory=list)
    descobertos: int = 0


@dataclass
class ResultadoExploracao:
    """Resultado de uma execução de BFS ou DFS (docs/03-modelo-de-dados.md, seção 5.3)."""

    algoritmo: str
    encontrou: bool
    caminho: list[tuple[str | None, Any]] = field(default_factory=list)
    ordem_visita: list[Any] = field(default_factory=list)  # estados na ordem em que foram expandidos
    arvore: list[NoDeBusca] = field(default_factory=list)  # todos os nós descobertos
    max_fronteira: int = 0  # BFS: maior tamanho da fila; DFS: maior profundidade da recursão
    tempo_ms: float = 0.0
    cofre: CofreDeEstados | None = None  # estados visitados (AVL), para métricas e consultas
    passos: list[PassoDeBusca] = field(default_factory=list)  # só com registrar_passos

    @property
    def custo(self) -> int | None:
        """Número de travessias da rota (o custo é uniforme no jogo)."""
        return len(self.caminho) - 1 if self.encontrou else None

    @property
    def estados_explorados(self) -> int:
        return len(self.ordem_visita)

    @property
    def acoes(self) -> list[str]:
        return [acao for acao, _ in self.caminho[1:]]

    @property
    def altura_avl(self) -> int:
        return self.cofre.altura

    @property
    def rotacoes(self) -> int:
        return self.cofre.rotacoes

    @property
    def repetidos(self) -> int:
        return self.cofre.repetidos

    @property
    def colisoes(self) -> int:
        return self.cofre.colisoes


# --- Algoritmos ------------------------------------------------------------------------------------


class Busca(ABC):
    """Base das buscas: controle de visitados (cofre AVL), árvore de busca e medição de tempo.

    * ``registrar_eventos``: guarda o antes/depois de cada rotação da AVL (visualização).
    * ``registrar_passos``: guarda, a cada expansão, os estados gerados (com chave e
      classificação no cofre) e a fronteira — usado no "Próximo passo" da Fase 4.
    """

    nome = ""

    def __init__(self, registrar_eventos: bool = False, registrar_passos: bool = False) -> None:
        self.registrar_eventos = registrar_eventos
        self.registrar_passos = registrar_passos

    def executar(self, problema: ProblemaDeBusca) -> ResultadoExploracao:
        self._problema = problema
        self._cofre = CofreDeEstados(self.registrar_eventos)
        self._resultado = ResultadoExploracao(self.nome, encontrou=False, cofre=self._cofre)

        inicio = time.perf_counter()
        raiz = NoDeBusca(problema.inicial)
        self._descobrir(raiz, passo=None)
        final = self._buscar(raiz)
        self._fechar_passo()
        self._resultado.tempo_ms = (time.perf_counter() - inicio) * 1000

        if final is not None:
            self._resultado.encontrou = True
            self._resultado.caminho = final.caminho()
        return self._resultado

    @abstractmethod
    def _buscar(self, raiz: NoDeBusca) -> NoDeBusca | None:
        """Explora a partir de ``raiz``; devolve o nó do objetivo ou ``None``."""

    def _expandir(self, no: NoDeBusca) -> PassoDeBusca | None:
        """Registra a visita a ``no`` e, se pedido, abre o registro do passo."""
        self._resultado.ordem_visita.append(no.estado)
        if not self.registrar_passos:
            return None
        self._fechar_passo()
        passo = PassoDeBusca(no)
        self._resultado.passos.append(passo)
        return passo

    def _fechar_passo(self) -> None:
        """Anota no passo mais recente quantos nós a árvore tem ao terminá-lo."""
        if self._resultado.passos:
            self._resultado.passos[-1].descobertos = len(self._resultado.arvore)

    def _descobrir(self, no: NoDeBusca, passo: PassoDeBusca | None) -> bool:
        """Registra o estado no cofre; ``True`` só se ele for novo (repetidos e colisões são
        descartados)."""
        chave = self._problema.chave(no.estado)
        classificacao = self._cofre.registrar(chave, no.estado)
        if passo is not None:
            passo.gerados.append(Geracao(no, chave, classificacao))
        if classificacao is not Classificacao.NOVO:
            return False
        self._resultado.arvore.append(no)
        return True


class BuscaEmLargura(Busca):
    """BFS iterativa com a fila própria.

    Explora em níveis: todos os estados a 1 travessia, depois a 2, e assim por diante. Por isso,
    a primeira vez que chega ao objetivo é pelo **menor número de arestas** — que é o menor
    custo quando todas as arestas custam o mesmo (o caso do jogo). Com custos diferentes, isso
    não vale.
    """

    nome = "bfs"

    def _buscar(self, raiz: NoDeBusca) -> NoDeBusca | None:
        fila = Fila()
        fila.enqueue(raiz)
        try:
            while not fila.is_empty():
                no = fila.dequeue()
                passo = self._expandir(no)
                if self._problema.objetivo(no.estado):
                    if passo is not None:
                        passo.fronteira = [n.estado for n in fila]
                    return no
                for acao, sucessor in self._problema.sucessores(no.estado):
                    filho = no.filho(acao, sucessor)
                    if self._descobrir(filho, passo):
                        fila.enqueue(filho)
                if passo is not None:
                    passo.fronteira = [n.estado for n in fila]
            return None
        finally:
            self._resultado.max_fronteira = fila.tamanho_maximo


class BuscaEmProfundidade(Busca):
    """DFS recursiva: segue um caminho até o fim antes de voltar (backtracking).

    * Caso-base de sucesso: o estado atual é o objetivo.
    * Caso-base de falha: nenhum sucessor ainda não visitado (inclui ficar sem créditos).
    * Chamada recursiva: uma para cada sucessor ainda não visitado, em ordem.

    Para na **primeira** solução encontrada, que não é necessariamente a mais curta. A pilha
    é a própria pilha de chamadas; a profundidade é limitada pelos créditos (no mapa) ou pelo
    número de vértices (no grafo). No registro de passos, a fronteira é o caminho atual.
    """

    nome = "dfs"

    def _buscar(self, raiz: NoDeBusca) -> NoDeBusca | None:
        return self._visitar(raiz)

    def _visitar(self, no: NoDeBusca) -> NoDeBusca | None:
        passo = self._expandir(no)
        if passo is not None:
            passo.fronteira = [estado for _, estado in no.caminho()]
        self._resultado.max_fronteira = max(self._resultado.max_fronteira, no.profundidade)
        if self._problema.objetivo(no.estado):
            return no
        for acao, sucessor in self._problema.sucessores(no.estado):
            filho = no.filho(acao, sucessor)
            if self._descobrir(filho, passo):
                encontrado = self._visitar(filho)
                if encontrado is not None:
                    return encontrado
        return None


class BuscaAEstrela(Busca):
    """A* (bônus da seção 18): expande primeiro a situação de menor nota f = g + h.

    * g: custo já gasto até a situação (número de canais, pois o custo é uniforme);
    * h: ``problema.estimativa``, o mínimo que ainda falta, sem nunca superestimar.

    A fronteira é a fila de prioridade própria (heap mínimo); empates saem na ordem de chegada.
    Com h admissível, a primeira vez que o objetivo sai da fila é pelo menor custo, como na BFS,
    mas sem expandir as situações cuja nota já mostra que não levam a uma rota mais curta.
    """

    nome = "a*"

    def nota(self, no: NoDeBusca) -> float:
        return no.profundidade + self._problema.estimativa(no.estado)

    def _buscar(self, raiz: NoDeBusca) -> NoDeBusca | None:
        fronteira = FilaDePrioridade()
        fronteira.inserir(raiz, self.nota(raiz))
        try:
            while not fronteira.is_empty():
                no = fronteira.remover_menor()
                passo = self._expandir(no)
                if self._problema.objetivo(no.estado):
                    if passo is not None:
                        passo.fronteira = [n.estado for n in fronteira]
                    return no
                for acao, sucessor in self._problema.sucessores(no.estado):
                    filho = no.filho(acao, sucessor)
                    if self._descobrir(filho, passo):
                        fronteira.inserir(filho, self.nota(filho))
                if passo is not None:
                    passo.fronteira = [n.estado for n in fronteira]
            return None
        finally:
            self._resultado.max_fronteira = fronteira.tamanho_maximo
