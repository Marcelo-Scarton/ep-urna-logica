"""Triagem de evidências: a mecânica da Fase 2, reaproveitada no passo 3 da Fase 5.

Regras e ações em docs/02-regras.md, seções 2.1 a 2.4. A sequência de custódia não está escrita
no código: decorre das regras R1 (assinatura válida) e R2 (ordem de horário).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from urna.core.evidencia import Evidencia
from urna.core.fila import Fila
from urna.core.lista_ligada import ListaDuplamenteLigada
from urna.core.ordenacao import MergeSort
from urna.core.pilha import Pilha
from urna.core.resultado import ResultadoAcao


class RegrasDeCustodia:
    """R1 e R2 como funções de verificação (seção 6.3 do enunciado)."""

    @staticmethod
    def pode_entrar_na_custodia(evidencia: Evidencia, custodia: ListaDuplamenteLigada) -> ResultadoAcao:
        if not evidencia.assinatura_valida:  # R1
            return ResultadoAcao.recusado(
                f"{evidencia.id_evidencia} tem assinatura inválida e não pode entrar na custódia."
            )
        if not custodia.is_empty() and evidencia.horario_lacre <= custodia.ultimo.horario_lacre:  # R2
            return ResultadoAcao.recusado(
                f"{evidencia.rotulo} não pode entrar: a custódia já termina em {custodia.ultimo.rotulo}."
            )
        return ResultadoAcao.aceito()

    @staticmethod
    def pode_ir_para_quarentena(evidencia: Evidencia) -> ResultadoAcao:
        if evidencia.assinatura_valida:
            return ResultadoAcao.recusado(
                f"{evidencia.id_evidencia} tem assinatura válida e não pode ir para a quarentena."
            )
        return ResultadoAcao.aceito()

    @staticmethod
    def sequencia_esperada(evidencias: Iterable[Evidencia]) -> list[Evidencia]:
        """Custódia correta deduzida das regras: válidas (R1) em ordem de horário (R2), pelo
        Merge Sort próprio. Usada na verificação e exibida ao jogador como objetivo da triagem
        (calculada a partir das evidências, nunca fixada no código)."""
        validas = [e for e in evidencias if e.assinatura_valida]
        return MergeSort().ordenar(validas, lambda e: e.horario_lacre).lista

    @classmethod
    def e_jogavel(cls, chegada: list[Evidencia]) -> bool:
        """Existe solução com uma única pilha de espera? Simula a estratégia gulosa: aceitar
        sempre que possível e, senão, guardar na pilha. Com uma pilha, a ordem de chegada das
        válidas não pode conter o padrão "médio, maior, menor" (permutação 2-3-1)."""
        ordem = [e.id_evidencia for e in cls.sequencia_esperada(chegada)]
        proxima, espera = 0, Pilha()
        for evidencia in chegada:
            if not evidencia.assinatura_valida:
                continue
            espera.push(evidencia.id_evidencia)
            while not espera.is_empty() and espera.peek() == ordem[proxima]:
                espera.pop()
                proxima += 1
        return espera.is_empty()


class Origem(Enum):
    FILA = "fila de entrada"
    PILHA = "pilha temporária"


class Destino(Enum):
    CUSTODIA = "custódia"
    PILHA = "pilha temporária"
    QUARENTENA = "quarentena"


@dataclass(frozen=True)
class Movimentacao:
    """Ação aceita, guardada na pilha de histórico para o Desfazer."""

    evidencia: Evidencia
    origem: Origem
    destino: Destino


@dataclass(frozen=True)
class JogadaTriagem:
    """Resposta a uma ação. ``movimentacao``: o que foi movido (para a interface destacar);
    ``desfeita``: a movimentação foi revertida pelo Desfazer (a evidência voltou à origem)."""

    acao: ResultadoAcao
    impasse: str | None = None
    concluida_agora: bool = False
    movimentacao: Movimentacao | None = None
    desfeita: bool = False


class Triagem:
    """Fila de entrada, pilha temporária, custódia, quarentena e histórico (seção 2.2)."""

    ACOES = (
        "aceitar_da_fila",
        "guardar_na_pilha",
        "aceitar_da_pilha",
        "quarentena_da_fila",
        "quarentena_da_pilha",
        "desfazer",
    )

    def __init__(self, evidencias: list[Evidencia]) -> None:
        self.evidencias = list(evidencias)  # ordem de chegada
        self.regras = RegrasDeCustodia()
        self.reiniciar()

    @property
    def custodia_esperada(self) -> list[Evidencia]:
        """O objetivo da triagem: a sequência que as regras R1 e R2 determinam."""
        return self.regras.sequencia_esperada(self.evidencias)

    def reiniciar(self) -> None:
        self.fila = Fila()
        for evidencia in self.evidencias:
            self.fila.enqueue(evidencia)
        self.pilha = Pilha()
        self.custodia = ListaDuplamenteLigada()
        self.quarentena = ListaDuplamenteLigada()
        self.historico = Pilha()

    # --- Ações -------------------------------------------------------------------------------

    def aceitar_da_fila(self) -> JogadaTriagem:
        return self._mover(Origem.FILA, Destino.CUSTODIA)

    def guardar_na_pilha(self) -> JogadaTriagem:
        return self._mover(Origem.FILA, Destino.PILHA)

    def aceitar_da_pilha(self) -> JogadaTriagem:
        return self._mover(Origem.PILHA, Destino.CUSTODIA)

    def quarentena_da_fila(self) -> JogadaTriagem:
        return self._mover(Origem.FILA, Destino.QUARENTENA)

    def quarentena_da_pilha(self) -> JogadaTriagem:
        return self._mover(Origem.PILHA, Destino.QUARENTENA)

    def desfazer(self) -> JogadaTriagem:
        """Desempilha a ação mais recente e reverte seu efeito.

        A fila não permite inserir na frente (FIFO): para devolver uma evidência à frente, a
        fila é reconstruída com ela primeiro, seguida das demais na mesma ordem — O(n).
        """
        if self.historico.is_empty():
            return JogadaTriagem(ResultadoAcao.recusado("Nenhuma ação para desfazer."))
        mov = self.historico.pop()
        if mov.destino is Destino.PILHA:
            self.pilha.pop()
        else:
            self._estrutura_destino(mov.destino).remover_fim()
        if mov.origem is Origem.PILHA:
            self.pilha.push(mov.evidencia)
        else:
            self._devolver_a_frente_da_fila(mov.evidencia)
        mensagem = f"Desfeito: {mov.evidencia.id_evidencia} voltou para a {mov.origem.value}."
        return JogadaTriagem(ResultadoAcao.aceito(mensagem), movimentacao=mov, desfeita=True)

    # --- Situação ----------------------------------------------------------------------------

    @property
    def concluida(self) -> bool:
        """Fila e pilha vazias e custódia com todas as válidas (a ordem já é garantida por R2)."""
        validas = sum(1 for e in self.evidencias if e.assinatura_valida)
        return self.fila.is_empty() and self.pilha.is_empty() and len(self.custodia) == validas

    def impasse(self) -> str | None:
        """Mensagem de impasse, ou ``None`` se ainda há como concluir.

        1. Evidência válida não processada com horário anterior ao fim da custódia (R2 a barra).
        2. Na pilha, uma válida sobre outra válida de horário anterior: a de baixo só sai depois
           da de cima, que só pode entrar depois dela.
        """
        if not self.custodia.is_empty():
            ultima = self.custodia.ultimo
            for evidencia in [*self.fila, *self.pilha]:
                if evidencia.assinatura_valida and evidencia.horario_lacre < ultima.horario_lacre:
                    return (
                        f"Impasse: {evidencia.rotulo} não poderá mais entrar na custódia. "
                        "Use Desfazer ou Reinicie a fase."
                    )
        validas_na_pilha = [e for e in self.pilha if e.assinatura_valida]  # do topo para a base
        for de_cima, de_baixo in zip(validas_na_pilha, validas_na_pilha[1:]):
            if de_cima.horario_lacre > de_baixo.horario_lacre:
                return (
                    f"Impasse: {de_baixo.rotulo} está sob {de_cima.rotulo} na pilha e precisa entrar "
                    "antes dela. Use Desfazer ou Reinicie a fase."
                )
        return None

    # --- Auxiliares --------------------------------------------------------------------------

    def _mover(self, origem: Origem, destino: Destino) -> JogadaTriagem:
        estrutura = self.fila if origem is Origem.FILA else self.pilha
        if estrutura.is_empty():
            return JogadaTriagem(ResultadoAcao.recusado(f"A {origem.value} está vazia."))
        evidencia = estrutura.peek()

        verificacao = self._verificar(evidencia, destino)
        if not verificacao:
            return JogadaTriagem(verificacao)  # recusa não altera nenhuma estrutura

        if origem is Origem.FILA:
            self.fila.dequeue()
        else:
            self.pilha.pop()
        if destino is Destino.PILHA:
            self.pilha.push(evidencia)
        else:
            self._estrutura_destino(destino).inserir_fim(evidencia)
        movimentacao = Movimentacao(evidencia, origem, destino)
        self.historico.push(movimentacao)

        concluida = self.concluida
        mensagem = f"{evidencia.id_evidencia}: {origem.value} → {destino.value}."
        return JogadaTriagem(
            ResultadoAcao.aceito(mensagem),
            impasse=None if concluida else self.impasse(),
            concluida_agora=concluida,
            movimentacao=movimentacao,
        )

    def _verificar(self, evidencia: Evidencia, destino: Destino) -> ResultadoAcao:
        if destino is Destino.CUSTODIA:
            return self.regras.pode_entrar_na_custodia(evidencia, self.custodia)
        if destino is Destino.QUARENTENA:
            return self.regras.pode_ir_para_quarentena(evidencia)
        return ResultadoAcao.aceito()  # guardar na pilha: basta a fila não estar vazia

    def _estrutura_destino(self, destino: Destino) -> ListaDuplamenteLigada:
        return self.custodia if destino is Destino.CUSTODIA else self.quarentena

    def _devolver_a_frente_da_fila(self, evidencia: Evidencia) -> None:
        restantes = list(self.fila)
        self.fila = Fila()
        for item in (evidencia, *restantes):
            self.fila.enqueue(item)
