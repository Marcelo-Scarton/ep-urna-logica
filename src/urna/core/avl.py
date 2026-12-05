"""Árvore AVL — implementação própria do cofre de estados (Fase 4; seção 8.1 do enunciado).

Árvore binária de busca que se mantém balanceada: em todo nó, as alturas das subárvores
esquerda e direita diferem no máximo em 1. Com isso, a altura é O(log n) (no máximo
≈ 1,44·log₂ n) e busca e inserção custam O(log n), pois percorrem um único caminho raiz–folha
e cada rotação custa O(1).

Convenções: folha tem altura 1; subárvore vazia tem altura 0;
fator de balanceamento ``FB = altura(esquerda) − altura(direita)``.

Remoção não é implementada: não é exigida e o jogo nunca remove estados do cofre.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from urna.core.pilha import Pilha


class NoAVL:
    """Nó da AVL: chave, valor associado, filhos e altura (guardada para FB em O(1))."""

    __slots__ = ("chave", "valor", "esquerda", "direita", "altura")

    def __init__(self, chave: Any, valor: Any) -> None:
        self.chave = chave
        self.valor = valor
        self.esquerda: NoAVL | None = None
        self.direita: NoAVL | None = None
        self.altura = 1

    @property
    def fator_balanceamento(self) -> int:
        return _altura(self.esquerda) - _altura(self.direita)


@dataclass(frozen=True)
class Instantaneo:
    """Cópia imutável de uma subárvore, para desenhar o "antes e depois" de uma rotação."""

    chave: Any
    altura: int
    fator_balanceamento: int
    esquerda: Instantaneo | None = None
    direita: Instantaneo | None = None

    def desenhar(self) -> str:
        """Desenho em texto, deitado: a subárvore direita fica acima, a esquerda abaixo."""
        linhas: list[str] = []
        self._desenhar(linhas, nivel=0)
        return "\n".join(linhas)

    def _desenhar(self, linhas: list[str], nivel: int) -> None:
        if self.direita:
            self.direita._desenhar(linhas, nivel + 1)
        linhas.append(f"{'    ' * nivel}{self.chave} (h={self.altura}, FB={self.fator_balanceamento:+d})")
        if self.esquerda:
            self.esquerda._desenhar(linhas, nivel + 1)


@dataclass(frozen=True)
class EventoRotacao:
    """Registro de uma rotação: tipo, chave do nó desbalanceado e a subárvore antes e depois."""

    tipo: str
    chave: Any
    antes: Instantaneo
    depois: Instantaneo


@dataclass(frozen=True)
class ResultadoBusca:
    """Resultado de uma busca: se achou, o valor e o caminho de chaves percorrido."""

    encontrado: bool
    valor: Any = None
    caminho: list = field(default_factory=list)


@dataclass(frozen=True)
class ResultadoInsercao:
    """``inserido`` é falso quando a chave já existia; ``valor`` é então o que estava guardado."""

    inserido: bool
    valor: Any


class ArvoreAVL:
    """Árvore AVL com busca, inserção e as quatro rotações, instrumentada para as métricas.

    Se ``registrar_eventos`` for verdadeiro, cada rotação guarda cópias da subárvore antes e
    depois (usado na visualização da Fase 4 e no relatório). Fica desligado por padrão porque
    copiar subárvores tem custo e o solver não precisa disso.
    """

    SIMPLES_DIREITA = "simples à direita (LL)"
    SIMPLES_ESQUERDA = "simples à esquerda (RR)"
    DUPLA_ESQUERDA_DIREITA = "dupla esquerda-direita (LR)"
    DUPLA_DIREITA_ESQUERDA = "dupla direita-esquerda (RL)"

    def __init__(self, registrar_eventos: bool = False) -> None:
        self.raiz: NoAVL | None = None
        self.registrar_eventos = registrar_eventos
        self.rotacoes = {
            tipo: 0
            for tipo in (
                self.SIMPLES_DIREITA,
                self.SIMPLES_ESQUERDA,
                self.DUPLA_ESQUERDA_DIREITA,
                self.DUPLA_DIREITA_ESQUERDA,
            )
        }
        self.eventos: list[EventoRotacao] = []
        self._tamanho = 0
        self._ultima_insercao: ResultadoInsercao | None = None

    # --- Consulta ------------------------------------------------------------------------

    @property
    def altura(self) -> int:
        return _altura(self.raiz)

    @property
    def total_rotacoes(self) -> int:
        return sum(self.rotacoes.values())

    def __len__(self) -> int:
        return self._tamanho

    def __contains__(self, chave: Any) -> bool:
        return self.buscar(chave).encontrado

    def buscar(self, chave: Any) -> ResultadoBusca:
        """Busca iterativa: desce comparando chaves e registra o caminho percorrido."""
        caminho = []
        no = self.raiz
        while no is not None:
            caminho.append(no.chave)
            if chave == no.chave:
                return ResultadoBusca(True, no.valor, caminho)
            no = no.esquerda if chave < no.chave else no.direita
        return ResultadoBusca(False, None, caminho)

    def em_ordem(self) -> Iterator[tuple[Any, Any]]:
        """Pares (chave, valor) em ordem crescente de chave."""
        pilha = Pilha()  # percurso iterativo com a pilha própria
        no = self.raiz
        while not pilha.is_empty() or no is not None:
            while no is not None:
                pilha.push(no)
                no = no.esquerda
            no = pilha.pop()
            yield no.chave, no.valor
            no = no.direita

    def instantaneo(self) -> Instantaneo | None:
        """Cópia da árvore inteira (para exibição)."""
        return _copiar(self.raiz)

    # --- Inserção ------------------------------------------------------------------------

    def inserir(self, chave: Any, valor: Any = None) -> ResultadoInsercao:
        """Insere ``chave`` → ``valor``; se a chave já existir, não insere e devolve o valor guardado."""
        self.raiz = self._inserir(self.raiz, chave, valor)
        return self._ultima_insercao

    def _inserir(self, no: NoAVL | None, chave: Any, valor: Any) -> NoAVL:
        """Inserção recursiva; na volta da recursão, atualiza alturas e rebalanceia."""
        if no is None:  # caso-base: posição livre encontrada
            self._tamanho += 1
            self._ultima_insercao = ResultadoInsercao(True, valor)
            return NoAVL(chave, valor)
        if chave == no.chave:  # caso-base: chave já existe
            self._ultima_insercao = ResultadoInsercao(False, no.valor)
            return no
        if chave < no.chave:
            no.esquerda = self._inserir(no.esquerda, chave, valor)
        else:
            no.direita = self._inserir(no.direita, chave, valor)
        return self._rebalancear(no)

    def _rebalancear(self, no: NoAVL) -> NoAVL:
        """Atualiza a altura de ``no`` e aplica a rotação necessária (casos LL, RR, LR, RL)."""
        _atualizar_altura(no)
        fb = no.fator_balanceamento
        if fb > 1:  # pesado à esquerda
            if no.esquerda.fator_balanceamento >= 0:
                return self._registrar(self.SIMPLES_DIREITA, no, lambda: _rotacionar_direita(no))
            return self._registrar(self.DUPLA_ESQUERDA_DIREITA, no, lambda: _rotacao_dupla_esquerda_direita(no))
        if fb < -1:  # pesado à direita
            if no.direita.fator_balanceamento <= 0:
                return self._registrar(self.SIMPLES_ESQUERDA, no, lambda: _rotacionar_esquerda(no))
            return self._registrar(self.DUPLA_DIREITA_ESQUERDA, no, lambda: _rotacao_dupla_direita_esquerda(no))
        return no

    def _registrar(self, tipo: str, no: NoAVL, rotacionar) -> NoAVL:
        """Executa a rotação, conta-a e, se habilitado, guarda o antes e depois da subárvore."""
        antes = _copiar(no) if self.registrar_eventos else None
        nova_raiz = rotacionar()
        self.rotacoes[tipo] += 1
        if self.registrar_eventos:
            self.eventos.append(EventoRotacao(tipo, no.chave, antes, _copiar(nova_raiz)))
        return nova_raiz


# --- Funções auxiliares das rotações (operam apenas sobre nós) ------------------------------


def _altura(no: NoAVL | None) -> int:
    return no.altura if no is not None else 0


def _atualizar_altura(no: NoAVL) -> None:
    no.altura = 1 + max(_altura(no.esquerda), _altura(no.direita))


def _rotacionar_direita(y: NoAVL) -> NoAVL:
    """Rotação simples à direita: o filho esquerdo ``x`` sobe e ``y`` vira seu filho direito.

    ::

            y              x
           / \\            / \\
          x   C   →      A   y
         / \\                / \\
        A   B              B   C
    """
    x = y.esquerda
    y.esquerda = x.direita
    x.direita = y
    _atualizar_altura(y)
    _atualizar_altura(x)
    return x


def _rotacionar_esquerda(x: NoAVL) -> NoAVL:
    """Rotação simples à esquerda: espelho da rotação à direita."""
    y = x.direita
    x.direita = y.esquerda
    y.esquerda = x
    _atualizar_altura(x)
    _atualizar_altura(y)
    return y


def _rotacao_dupla_esquerda_direita(no: NoAVL) -> NoAVL:
    """Caso LR: rotação à esquerda no filho esquerdo, depois à direita no nó."""
    no.esquerda = _rotacionar_esquerda(no.esquerda)
    return _rotacionar_direita(no)


def _rotacao_dupla_direita_esquerda(no: NoAVL) -> NoAVL:
    """Caso RL: rotação à direita no filho direito, depois à esquerda no nó."""
    no.direita = _rotacionar_direita(no.direita)
    return _rotacionar_esquerda(no)


def _copiar(no: NoAVL | None) -> Instantaneo | None:
    if no is None:
        return None
    return Instantaneo(no.chave, no.altura, no.fator_balanceamento, _copiar(no.esquerda), _copiar(no.direita))
