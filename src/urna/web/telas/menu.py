"""Menu inicial (RF01), abertura da partida, progressão e saída."""

from __future__ import annotations

from fasthtml.common import A, APIRouter, Button, Div, H1, Input, Label, Nav, P, Redirect

from urna.game.jogo import Jogo
from urna.web.componentes import formulario, iris, pagina
from urna.web.narrativa import ABERTURA_DO_JOGO
from urna.web.sessao import jogos, sem_partida

rotas = APIRouter()


@rotas("/")
def get(session):
    jogo = jogos.obter(session)
    jogar = (
        [A(f"Continuar partida (Fase {jogo.numero_fase_atual})", href="/jogar"), A("Nova partida", href="/novo")]
        if jogo else [A("Jogar", href="/novo")]
    )
    return pagina(
        "Menu",
        H1("Urna Lógica: O Enigma da Eleição de Verídia"),
        P("Jogo de lógica e auditoria de dados. Todos os nomes, registros e resultados são fictícios.",
          cls="apagado"),
        Nav(
            *jogar,
            A("Resolver", href="/resolver"),
            A("Instruções", href="/instrucoes"),
            A("Resultados", href="/resultados"),
            A("Sair", href="/sair"),
            cls="menu-inicial",
        ),
    )


@rotas("/novo")
def get(session):
    jogo = jogos.obter(session)
    return pagina(
        "Nova partida",
        H1("Nova partida"),
        iris(*ABERTURA_DO_JOGO),
        formulario(
            "/novo",
            Div(
                Label("Codinome", Input(type="text", name="codinome", value=jogo.codinome if jogo else "",
                                        placeholder=Jogo.CODINOME_PADRAO, maxlength=30)),
                Label("Seed (reproduz a partida)", Input(type="number", name="seed",
                                                         value=jogo.seed if jogo else Jogo.SEED_PADRAO)),
                Button("Começar", cls="principal"),
                cls="linha-form",
            ),
        ),
        P("Uma nova partida volta à Fase 1, sem selos.", cls="apagado") if jogo else "",
        P(A("Voltar ao menu", href="/")),
    )


@rotas("/novo")
def post(session, codinome: str = "", seed: int = Jogo.SEED_PADRAO):
    jogos.criar(session, seed, codinome)
    return Redirect("/fase1")


@rotas("/jogar")
def get(session):
    jogo = jogos.obter(session)
    return Redirect(f"/fase{jogo.numero_fase_atual}") if jogo else Redirect("/novo")


@rotas("/avancar")
def post(session):
    jogo = jogos.obter(session)
    if jogo is None:
        return sem_partida()
    jogo.avancar()
    return Redirect(f"/fase{jogo.numero_fase_atual}")


@rotas("/reiniciar-fase")
def post(session):
    jogo = jogos.obter(session)
    if jogo is None:
        return sem_partida()
    jogo.reiniciar_fase()
    return Redirect(f"/fase{jogo.numero_fase_atual}")


@rotas("/sair")
def get(session):
    jogos.encerrar(session)
    return pagina("Até logo", H1("Até logo, Analista."), iris("A partida foi encerrada."), P(A("Voltar ao menu", href="/")))
