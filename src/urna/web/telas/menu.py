"""Menu inicial (RF01), abertura da partida, progressão e saída."""

from __future__ import annotations

from fasthtml.common import (
    H1, H2, H3, A, APIRouter, Article, Button, Div, Input, Label, Li, P, Redirect, Section, Strong, Ul,
)

from urna.game.jogo import Jogo
from urna.web.componentes import formulario, iris, pagina
from urna.web.narrativa import ABERTURA_DO_JOGO, INSTRUCOES_DAS_FASES, INTRODUCAO, TITULOS_DAS_FASES
from urna.web.sessao import jogos, sem_partida

rotas = APIRouter()


@rotas("/")
def get(session):
    jogo = jogos.obter(session)
    if jogo:
        chamadas = (A(f"Continuar partida · Fase {jogo.numero_fase_atual}", href="/jogar", cls="botao principal"),
                    A("Nova partida", href="/novo", cls="botao"))
    else:
        chamadas = (A("Começar partida", href="/novo", cls="botao principal"),
                    A("Como jogar", href="/instrucoes", cls="botao"))
    return pagina(
        "Início",
        Section(
            P("Jogo de lógica e auditoria de dados", cls="sobretitulo"),
            H1("O Enigma da Eleição de Verídia"),
            P(INTRODUCAO, cls="destaque"),
            Div(*chamadas, cls="chamadas"),
            cls="abertura",
        ),
        Section(
            H2("A missão"),
            iris(*ABERTURA_DO_JOGO[:3]),
            cls="secao",
        ),
        Section(
            H2("Cinco fases, cinco selos"),
            Div(*[cartao_da_fase(numero) for numero in TITULOS_DAS_FASES], cls="grade-fases"),
            cls="secao",
        ),
        Section(
            H2("Como funciona"),
            Ul(
                Li(Strong("Uma fase por vez. "), "Cada fase libera a seguinte quando você conquista o selo."),
                Li(Strong("Erros não estragam a partida. "),
                   "Ações inválidas são recusadas com uma explicação; em algumas fases é possível desfazer."),
                Li(Strong("Partidas reproduzíveis. "), "A seed define os dados: a mesma seed gera a mesma partida."),
                Li(Strong("Modo automático. "),
                   "Em Resolver, o computador resolve os mapas com BFS e DFS e mostra como explorou."),
                cls="lista-funciona",
            ),
            cls="secao",
        ),
        ativo="inicio",
    )


def cartao_da_fase(numero: int):
    return Article(
        P(f"Fase {numero}", cls="sobretitulo"),
        H3(TITULOS_DAS_FASES[numero]),
        P(INSTRUCOES_DAS_FASES[numero]),
        P(Jogo.SELOS[numero - 1], cls="selo-do-cartao"),
        cls="cartao-fase",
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
                Button("Começar a partida", cls="principal"),
                cls="linha-form",
            ),
        ),
        P("Uma nova partida volta à Fase 1, sem selos.", cls="apagado") if jogo else "",
        
        ativo="jogar",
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
    jogo = jogos.obter(session)
    if jogo is None:
        return pagina("Sair", H1("Nenhuma partida em andamento"),
                      P(A("Voltar ao início", href="/", cls="botao principal")))
    return pagina(
        "Sair",
        H1("Encerrar a partida?"),
        iris(f"Analista {jogo.codinome}, a partida está na Fase {jogo.numero_fase_atual} com "
             f"{len(jogo.selos)} de 5 selos. Ao encerrar, o progresso é perdido."),
        Div(
            A("Continuar jogando", href="/jogar", cls="botao principal"),
            formulario("/sair", Button("Encerrar partida", cls="perigo")),
            cls="chamadas",
        ),
    )


@rotas("/sair")
def post(session):
    jogos.encerrar(session)
    return pagina("Até logo", H1("Até logo, Analista."), iris("A partida foi encerrada."),
                  P(A("Voltar ao início", href="/", cls="botao principal")))
