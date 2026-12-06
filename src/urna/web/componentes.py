"""Componentes genéricos da interface: página, cabeçalho da partida, fala da ÍRIS, mensagens,
formulários com htmx e formatação de estados.

Todo formulário funciona de duas formas: com htmx (atualiza só o ``<main>``) e sem JavaScript
(envio normal do formulário), pois o servidor devolve a mesma página nos dois casos.
"""

from __future__ import annotations

from fasthtml.common import A, Button, Div, Form, H1, Input, Main, P, Span, Title

from urna.core.estado import Estado
from urna.core.mapas import AUTENTICACAO, SEQUENCIA, laudo
from urna.core.resultado import ResultadoAcao
from urna.game.jogo import Jogo
from urna.web.narrativa import TITULOS_DAS_FASES

ALVO = "#conteudo"

# --- Página e cabeçalho --------------------------------------------------------------------------


def pagina(titulo: str, *conteudo, jogo: Jogo | None = None):
    """Título da aba + ``<main id="conteudo">``: o alvo de todas as trocas do htmx."""
    return Title(f"{titulo} · Urna Lógica"), Main(cabecalho(jogo) if jogo else "", *conteudo, id="conteudo")


def cabecalho(jogo: Jogo):
    selos = [
        Span(("■ " if fase.selo else "□ ") + nome.removeprefix("Selo da "), cls="selo conquistado" if fase.selo else "selo")
        for nome, fase in zip(Jogo.SELOS, jogo.fases)
    ]
    return Div(
        Div(
            Span(f"Analista {jogo.codinome}", cls="ok"),
            Span(f" · seed {jogo.seed} · fase {jogo.numero_fase_atual} de 5", cls="apagado"),
        ),
        Div(Span("SELOS", cls="apagado"), *selos, cls="selos"),
        Div(
            acao("Reiniciar fase", "/reiniciar-fase", classe="discreto"),
            A("Menu", href="/"),
            cls="menu-partida",
        ),
        cls="cabecalho",
    )


def titulo_da_fase(numero: int):
    return H1(f"Fase {numero} — {TITULOS_DAS_FASES[numero]}")


def iris(*falas: str):
    return Div(*[P(f) for f in falas if f], cls="iris")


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
        mensagem(f"{nome} conquistado!", "selo-novo"),
        acao(f"Avançar para a Fase {proxima}", "/avancar", classe="principal") if proxima <= 5 else "",
    )


# --- Formulários ---------------------------------------------------------------------------------


def acao(rotulo: str, url: str, classe: str = "", **campos):
    """Botão que envia um POST para ``url``, com campos ocultos opcionais."""
    ocultos = [Input(type="hidden", name=nome, value=str(valor)) for nome, valor in campos.items()]
    return Form(*ocultos, Button(rotulo, cls=classe), cls="acao", **atributos_de_envio(url))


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
