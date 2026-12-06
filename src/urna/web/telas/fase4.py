"""Tela da Fase 4: chave de estado, exploração da ÍRIS passo a passo e consultas ao cofre."""

from __future__ import annotations

from fasthtml.common import H2, H3, APIRouter, Button, Div, Input, Label, Option, P, Select, Span

from urna.core.busca import PassoDeBusca
from urna.core.cofre import Classificacao
from urna.core.mapas import AUTENTICACAO, SEQUENCIA
from urna.game.fase4 import ConsultaAoCofre, Fase4
from urna.game.jogo import Jogo
from urna.web.componentes import (
    acao,
    expansivel,
    formatar_chave,
    formatar_estado,
    formulario,
    iris,
    mensagem,
    nome_da_pista,
    pagina,
    resultado,
    titulo_da_fase,
)
from urna.web.narrativa import ABERTURAS_DAS_FASES
from urna.web.paineis import desenho_avl, tabela
from urna.web.sessao import com_fase
from urna.web.telas.fases_1_a_3 import selo_ou_nada

rotas = APIRouter()

CLASSES = {Classificacao.NOVO: "ok", Classificacao.REPETIDO: "apagado", Classificacao.COLISAO: "erro"}


def tela_fase4(jogo: Jogo, aviso=None, consulta=None):
    fase = jogo.fase4
    return pagina(
        "Fase 4",
        titulo_da_fase(4),
        iris(*ABERTURAS_DAS_FASES[4]),
        H2("Chave de estado"),
        formulario_chave(fase),
        resultado(aviso),
        exploracao(fase) if fase.exploracao else "",
        consultas(fase, consulta) if fase.exploracao_bem_sucedida else "",
        selo_ou_nada(jogo, 4),
        jogo=jogo,
    )


def formulario_chave(fase: Fase4):
    marcados = set(fase.componentes or ())
    caixas = [
        Label(Input(type="checkbox", name="componentes", value=c, checked=c in marcados), rotulo, cls="marcar")
        for c, rotulo in Fase4.COMPONENTES.items()
    ]
    return formulario("/fase4/explorar", Div(*caixas, Button("Explorar com esta chave", cls="principal"), cls="linha-form"))


def exploracao(fase: Fase4):
    r = fase.exploracao
    k, total = fase.passos_exibidos, len(r.passos)
    controles = Div(
        acao("Próximo passo", "/fase4/passo") if not fase.terminou else "",
        acao("Executar tudo", "/fase4/tudo") if not fase.terminou else "",
        Span(f"passo {k} de {total}", cls="apagado mono"),
    )
    exibidos = r.passos[:k]
    gerados = [g for p in exibidos for g in p.gerados]
    contagem = {c: sum(1 for g in gerados if g.classificacao is c) for c in Classificacao}
    contadores = tabela(
        ("No cofre", "Repetidos", "Colisões", "Expandidos"),
        [(1 + contagem[Classificacao.NOVO], contagem[Classificacao.REPETIDO], contagem[Classificacao.COLISAO], k)],
    )
    return Div(
        H2("Exploração da ÍRIS (BFS)"),
        controles,
        contadores,
        passo(exibidos[-1]) if exibidos else P("Clique em Próximo passo para ver a primeira expansão.", cls="apagado"),
        final(fase) if fase.terminou else "",
    )


def passo(p: PassoDeBusca):
    linhas, classes = [], []
    for g in p.gerados:
        linhas.append((g.no.acao, formatar_estado(g.no.estado), formatar_chave(g.chave), g.classificacao.value))
        classes.append("destaque" if g.classificacao is Classificacao.COLISAO else "")
    fila = " | ".join(formatar_estado(e) for e in p.fronteira) or "vazia"
    return Div(
        H3(f"Expandindo {formatar_estado(p.no.estado)}"),
        tabela(("Para", "Estado gerado", "Chave", "No cofre"), linhas, classes) if linhas
        else P("Nenhum movimento válido a partir daqui.", cls="apagado"),
        P(Span("Fila: ", cls="apagado"), Span(fila, cls="mono")),
    )


def final(fase: Fase4):
    r = fase.exploracao
    eventos = r.cofre.arvore.eventos
    return Div(
        iris(fase.fala_da_iris()),
        tabela(
            ("Rota", "Estados no cofre", "Altura da AVL", "Rotações", "Repetidos", "Colisões"),
            [(" → ".join(["A", *r.acoes]) if r.encontrou else "não encontrada", r.cofre.inseridos,
              r.altura_avl, r.rotacoes, r.repetidos, r.colisoes)],
        ),
        expansivel("Árvore AVL do cofre", desenho_avl(r.cofre.arvore.instantaneo()),
                   detalhe="chave, altura h e fator de balanceamento FB de cada nó"),
        expansivel(
            "Registro de rotações",
            *[Div(P(f"{i}. Rotação {e.tipo} no nó {formatar_chave(e.chave)}", cls="mono"),
                  Div(Div(P("Antes", cls="apagado"), desenho_avl(e.antes)),
                      Div(P("Depois", cls="apagado"), desenho_avl(e.depois)), cls="colunas"))
              for i, e in enumerate(eventos, start=1)],
            detalhe=f"{len(eventos)} rotações, com a árvore antes e depois de cada uma",
        ),
    )


def consultas(fase: Fase4, consulta: ConsultaAoCofre | None):
    sistemas = [Option(f"{v.id} · {v.nome}", value=v.id) for v in fase.grafo.vertices()]
    pistas = [Label(Input(type="checkbox", name="pistas", value=p), nome_da_pista(p), cls="marcar")
              for p in (AUTENTICACAO, SEQUENCIA)]
    feitas = [
        ("Estado visitado (encontrado)", "✓" if fase.consultou_existente else "pendente"),
        ("Estado nunca visitado (não encontrado)", "✓" if fase.consultou_inexistente else "pendente"),
    ]
    return Div(
        H2("Consulta ao cofre"),
        formulario(
            "/fase4/consultar",
            Div(
                Label("Posição", Select(*sistemas, name="posicao")),
                *pistas,
                Label("Créditos", Input(type="number", name="creditos", value=6, min=0, max=6)),
                Button("Buscar no cofre", cls="principal"),
                cls="linha-form",
            ),
        ),
        resultado_consulta(consulta) if consulta else "",
        tabela(("Consulta exigida", "Situação"), feitas),
    )


def resultado_consulta(c: ConsultaAoCofre):
    caminho = " → ".join(formatar_chave(ch) for ch in c.caminho) or "(árvore vazia)"
    texto = f"{formatar_estado(c.estado)}: {'encontrado' if c.encontrado else 'não encontrado'}"
    return Div(mensagem(texto, "ok" if c.encontrado else "alerta"),
               P(Span("Caminho na árvore: ", cls="apagado"), Span(caminho, cls="mono")))


@rotas("/fase4")
def get(session):
    return com_fase(session, 4, tela_fase4)


@rotas("/fase4/explorar")
def post(session, componentes: list[str] = None):
    return com_fase(session, 4, lambda jogo: tela_fase4(jogo, jogo.fase4.explorar(tuple(componentes or ()))))


@rotas("/fase4/passo")
def post(session):
    def avancar(jogo: Jogo):
        jogo.fase4.proximo_passo()
        return tela_fase4(jogo)

    return com_fase(session, 4, avancar)


@rotas("/fase4/tudo")
def post(session):
    def tudo(jogo: Jogo):
        jogo.fase4.executar_tudo()
        return tela_fase4(jogo)

    return com_fase(session, 4, tudo)


@rotas("/fase4/consultar")
def post(session, posicao: str = "", pistas: list[str] = None, creditos: int = 0):
    def consultar(jogo: Jogo):
        r = jogo.fase4.consultar(posicao, frozenset(pistas or ()), creditos)
        return tela_fase4(jogo, consulta=r) if isinstance(r, ConsultaAoCofre) else tela_fase4(jogo, aviso=r)

    return com_fase(session, 4, consultar)
