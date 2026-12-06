"""Partidas em memória, uma por sessão de navegador, e regras de acesso às fases."""

from __future__ import annotations

import uuid

from fasthtml.common import H1, A, P

from urna.game.jogo import Jogo
from urna.web.componentes import iris, pagina, titulo_da_fase


class RepositorioDeJogos:
    """Mantém em memória uma partida por sessão (o jogo roda localmente, sem banco de dados)."""

    CHAVE_SESSAO = "id_jogo"

    def __init__(self) -> None:
        self._jogos: dict[str, Jogo] = {}

    def obter(self, session: dict) -> Jogo | None:
        return self._jogos.get(session.get(self.CHAVE_SESSAO))

    def criar(self, session: dict, seed: int, codinome: str) -> Jogo:
        self.encerrar(session)
        id_jogo = uuid.uuid4().hex
        session[self.CHAVE_SESSAO] = id_jogo
        self._jogos[id_jogo] = Jogo(seed, codinome)
        return self._jogos[id_jogo]

    def encerrar(self, session: dict) -> None:
        self._jogos.pop(session.pop(self.CHAVE_SESSAO, None), None)


jogos = RepositorioDeJogos()


def sem_partida():
    return pagina(
        "Sem partida",
        H1("Nenhuma partida em andamento"),
        iris("Não há partida em andamento nesta sessão."),
        P(A("Começar uma partida", href="/novo", cls="botao principal")),
    )


def acesso_negado(jogo: Jogo, numero: int):
    """Campanha sem volta: só a fase atual pode ser jogada."""
    if numero < jogo.numero_fase_atual:
        fala = "Esta fase já foi concluída e não pode ser reaberta: a campanha segue sem volta."
    else:
        fala = "Esta fase ainda está bloqueada. Conquiste o selo da fase atual para avançar."
    return pagina(
        f"Fase {numero}",
        titulo_da_fase(numero),
        iris(fala),
        P(A(f"Ir para a fase atual (Fase {jogo.numero_fase_atual})", href=f"/fase{jogo.numero_fase_atual}", cls="botao principal")),
        jogo=jogo,
    )


def com_fase(session: dict, numero: int, desenhar):
    """Executa ``desenhar(jogo)`` se ``numero`` for a fase atual da partida da sessão."""
    jogo = jogos.obter(session)
    if jogo is None:
        return sem_partida()
    if jogo.numero_fase_atual != numero:
        return acesso_negado(jogo, numero)
    return desenhar(jogo)
