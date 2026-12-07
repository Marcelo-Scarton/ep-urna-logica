"""Componentes genéricos da interface: página, cabeçalho da partida, fala da ÍRIS, mensagens,
formulários com htmx e formatação de estados.

Todo formulário funciona de duas formas: com htmx (atualiza só o ``<main>``) e sem JavaScript
(envio normal do formulário), pois o servidor devolve a mesma página nos dois casos.
"""

from __future__ import annotations

from fasthtml.common import A, Button, Details, Div, Footer, Form, H1, Header, Input, Li, Main, Nav, Ol, P, Span, Summary, Title

from urna.core.estado import Estado
from urna.core.mapas import AUTENTICACAO, SEQUENCIA, laudo
from urna.core.resultado import ResultadoAcao
from urna.game.jogo import Jogo
from urna.web.narrativa import TITULOS_DAS_FASES

ALVO = "#conteudo"

# Itens do menu superior: (seção, rótulo, endereço). "Sair" fica à direita, separado.
MENU = (
    ("inicio", "Início", "/"),
    ("jogar", "Jogar", "/jogar"),
    ("resolver", "Resolver", "/resolver"),
    ("resultados", "Resultados", "/resultados"),
    ("instrucoes", "Instruções", "/instrucoes"),
    ("editor", "Editor", "/editor"),
)

# --- Página, menu superior e barra da partida -------------------------------------------------------


def pagina(titulo: str, *conteudo, jogo: Jogo | None = None, ativo: str | None = None):
    """Título da aba + ``<div id="conteudo">`` (menu, conteúdo e rodapé): o alvo das trocas do htmx.

    Telas de fase recebem ``jogo`` e mostram a barra da partida; o item ativo do menu é "Jogar".
    """
    ativo = ativo or ("jogar" if jogo else None)
    return Title(f"{titulo} · Urna Lógica"), Div(
        menu_superior(ativo),
        Main(barra_da_partida(jogo) if jogo else "", *conteudo),
        Footer(P("Urna Lógica · Verídia e todos os seus dados são fictícios. "
                 "A auditoria verifica a consistência dos dados, não quem venceu.")),
        id="conteudo",
        cls="app",
    )


def menu_superior(ativo: str | None):
    itens = [
        Li(A(rotulo, href=url, aria_current="page" if secao == ativo else None,
             cls="ativo" if secao == ativo else None))
        for secao, rotulo, url in MENU
    ]
    return Header(
        Nav(
            A(Span("UL", cls="marca-sigla"), "Urna Lógica", href="/", cls="marca"),
            Ol(*itens, cls="menu"),
            A("Sair", href="/sair", cls="sair"),
            aria_label="Menu principal",
        ),
        cls="topo",
    )


def barra_da_partida(jogo: Jogo):
    """Quem joga e o progresso dos cinco selos; "Reiniciar fase" separado, com confirmação."""
    etapas = []
    for numero, (nome, fase) in enumerate(zip(Jogo.SELOS, jogo.fases), start=1):
        situacao = "feita" if fase.selo else "atual" if numero == jogo.numero_fase_atual else ""
        etapas.append(Li(Span("✓" if fase.selo else str(numero), cls="marcador"),
                         Span(nome.removeprefix("Selo da "), cls="rotulo"), cls=situacao or None,
                         title=f"Fase {numero} — {TITULOS_DAS_FASES[numero]}"))
    return Div(
        Div(Span(f"Analista {jogo.codinome}", cls="forte"), cls="identificacao"),
        Ol(*etapas, cls="progresso", aria_label="Selos de auditoria"),
        acao("Reiniciar fase", "/reiniciar-fase", classe="perigo pequeno",
             confirmar="Reiniciar a fase atual? O progresso e o selo desta fase serão perdidos."),
        cls="barra-partida",
    )


def titulo_da_fase(numero: int):
    return Div(P(f"Fase {numero} de 5", cls="sobretitulo"), H1(TITULOS_DAS_FASES[numero]), cls="titulo-fase")


def iris(*falas: str):
    return Div(Span("ÍRIS", cls="iris-nome"), Div(*[P(f) for f in falas if f]), cls="iris")


def expansivel(rotulo: str, *conteudo, detalhe: str = "", aberto: bool = False):
    """Conteúdo longo recolhido: o cabeçalho diz o que há dentro e se clicar mostra ou oculta."""
    return Details(
        Summary(Span(rotulo, cls="expansivel-rotulo"),
                Span(detalhe, cls="expansivel-detalhe") if detalhe else "",
                Span(cls="expansivel-acao", aria_hidden="true")),
        Div(*conteudo, cls="expansivel-corpo"),
        cls="expansivel",
        open=aberto,
    )


# --- Mensagens -----------------------------------------------------------------------------------


def mensagem(texto: str, tipo: str = ""):
    return Div(texto, cls=f"mensagem {tipo}".strip()) if texto else ""


def resultado(r: ResultadoAcao | None):
    """Mensagem verde (aceito) ou vermelha (recusado)."""
    if r is None or not r.mensagem:
        return ""
    return mensagem(r.mensagem, "ok" if r.ok else "erro")


def selo_conquistado(nome: str, numero_fase: int):
    proxima = numero_fase + 1
    return Div(
        Span(f"{nome} conquistado!", cls="selo-texto"),
        acao(f"Avançar para a Fase {proxima}", "/avancar", classe="principal") if proxima <= 5 else "",
        cls="mensagem selo-novo",
    )


# --- Formulários ---------------------------------------------------------------------------------


def acao(rotulo: str, url: str, classe: str = "", confirmar: str | None = None, **campos):
    """Botão que envia um POST para ``url``, com campos ocultos opcionais.

    ``confirmar`` pede confirmação antes de ações destrutivas (via htmx; sem JavaScript, envia direto).
    """
    ocultos = [Input(type="hidden", name=nome, value=str(valor)) for nome, valor in campos.items()]
    extras = {"hx_confirm": confirmar} if confirmar else {}
    return Form(*ocultos, Button(rotulo, cls=classe or None), cls="acao", **atributos_de_envio(url), **extras)


def formulario(url: str, *filhos, **extras):
    return Form(*filhos, **atributos_de_envio(url), **extras)


def atributos_de_envio(url: str) -> dict:
    return {"method": "post", "action": url, "hx_post": url, "hx_target": ALVO, "hx_swap": "outerHTML"}


# --- Formatação ----------------------------------------------------------------------------------

NOMES_DAS_PISTAS = {
    AUTENTICACAO: "autenticação",
    SEQUENCIA: "sequência",
    **{laudo(s): f"laudo S{s}" for s in (1, 2, 3, 4)},
}


def nome_da_pista(pista: str) -> str:
    return NOMES_DAS_PISTAS.get(pista, pista)


def formatar_pistas(pistas) -> str:
    return "{" + ", ".join(nome_da_pista(p) for p in sorted(pistas)) + "}"


def formatar_estado(estado: Estado) -> str:
    return f"({estado.posicao}, {formatar_pistas(estado.pistas)}, {estado.creditos} cr)"


def formatar_chave(chave) -> str:
    """Chave da AVL legível: tuplas de pistas viram conjuntos com nomes curtos."""
    partes = []
    for valor in chave if isinstance(chave, tuple) else (chave,):
        partes.append(formatar_pistas(valor) if isinstance(valor, tuple) else str(valor))
    return "(" + ", ".join(partes) + ")"
