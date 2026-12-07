"""Telas das Fases 1 (ordenação), 2 (triagem) e 3 (mapa)."""

from __future__ import annotations

from fasthtml.common import H2, APIRouter

from urna.game.jogo import Jogo
from urna.web.componentes import iris, pagina, selo_conquistado, titulo_da_fase
from urna.web.narrativa import ABERTURAS_DAS_FASES
from urna.web.paineis import (
    criterios_de_ordenacao,
    formulario_ordenacao,
    painel_mapa,
    painel_triagem,
    resultado_mapa,
    resultado_ordenacao,
    resultado_triagem,
    tabela_registros,
)
from urna.web.sessao import com_fase

rotas = APIRouter()


def selo_ou_nada(jogo: Jogo, numero: int):
    return selo_conquistado(Jogo.SELOS[numero - 1], numero) if jogo.fases[numero - 1].selo else ""


# --- Fase 1 ------------------------------------------------------------------------------------


def tela_fase1(jogo: Jogo, jogada=None):
    fase = jogo.fase1
    return pagina(
        "Fase 1",
        titulo_da_fase(1),
        iris(*ABERTURAS_DAS_FASES[1]),
        formulario_ordenacao("/fase1/ordenar", fase.organizador),
        resultado_ordenacao(jogada),
        selo_ou_nada(jogo, 1),
        H2("Lote de registros"),
        tabela_registros(fase.lista),
        jogo=jogo,
    )


@rotas("/fase1")
def get(session):
    return com_fase(session, 1, tela_fase1)


@rotas("/fase1/ordenar")
def post(session, criterio1: str = "", criterio2: str = "", criterio3: str = "", algoritmo: str = ""):
    campos = tuple(c for c in (criterio1, criterio2, criterio3) if c)
    return com_fase(session, 1, lambda jogo: tela_fase1(jogo, jogo.fase1.ordenar(campos, algoritmo)))


@rotas("/ordenacao/criterios")
def get(criterio1: str = "", criterio2: str = "", criterio3: str = ""):
    """Seletores de critério redesenhados a cada mudança (Fases 1 e 5): sem campos repetidos."""
    return criterios_de_ordenacao((criterio1, criterio2, criterio3))


# --- Fase 2 ------------------------------------------------------------------------------------


def tela_fase2(jogo: Jogo, jogada=None):
    return pagina(
        "Fase 2",
        titulo_da_fase(2),
        iris(*ABERTURAS_DAS_FASES[2]),
        resultado_triagem(jogada),
        painel_triagem(jogo.fase2.triagem, "/fase2/acao", jogada),
        selo_ou_nada(jogo, 2),
        jogo=jogo,
    )


@rotas("/fase2")
def get(session):
    return com_fase(session, 2, tela_fase2)


@rotas("/fase2/acao")
def post(session, acao: str = ""):
    def executar(jogo: Jogo):
        if jogo.fase2.selo:
            return tela_fase2(jogo)  # concluída: as estruturas ficam como registro
        return tela_fase2(jogo, jogo.fase2.executar(acao))

    return com_fase(session, 2, executar)


# --- Fase 3 ------------------------------------------------------------------------------------


def tela_fase3(jogo: Jogo, jogada=None):
    return pagina(
        "Fase 3",
        titulo_da_fase(3),
        iris(*ABERTURAS_DAS_FASES[3]),
        resultado_mapa(jogada),
        painel_mapa(jogo.fase3.navegacao, "/fase3/mover", "/fase3/desfazer", mostrar_pistas=False),
        selo_ou_nada(jogo, 3),
        jogo=jogo,
    )


@rotas("/fase3")
def get(session):
    return com_fase(session, 3, tela_fase3)


@rotas("/fase3/mover")
def post(session, destino: str = ""):
    return com_fase(session, 3, lambda jogo: tela_fase3(jogo, jogo.fase3.mover(destino)))


@rotas("/fase3/desfazer")
def post(session):
    return com_fase(session, 3, lambda jogo: tela_fase3(jogo, jogo.fase3.desfazer()))
