"""Desenho da árvore de busca em SVG, gerado no servidor (relatório da Fase 5 e Resolver).

A árvore fica deitada: a raiz à esquerda e cada nível uma coluna à direita, porque a busca tem
poucos níveis (no máximo uns 10) e muitos nós por nível. Cada nó mostra a posição e, embaixo,
as pistas e os créditos (``L1 L3 · 5cr``); o estado completo aparece ao passar o mouse.

Posição vertical: folhas ocupam linhas consecutivas e cada nó fica no meio dos seus filhos,
como na AVL da Fase 4 (``avl_svg``), agora com qualquer número de filhos.
"""

from __future__ import annotations

from fasthtml.common import NotStr
from fasthtml.svg import G, Line, Rect, Svg, Text

from urna.core.busca import NoDeBusca
from urna.core.estado import Estado
from urna.core.mapas import AUTENTICACAO, SEQUENCIA
from urna.game.busca_passo_a_passo import QuadroDaBusca
from urna.web.componentes import formatar_estado

LARGURA_MINIMA, LARGURA_CARACTERE, FOLGA = 64, 5.4, 12  # o detalhe usa fonte de 8,5 px
ALTURA_NO, ESPACO_X, ESPACO_Y, MARGEM = 30, 34, 36, 10

SIGLAS_DAS_PISTAS = {AUTENTICACAO: "a", SEQUENCIA: "s"}


def sigla_da_pista(pista: str) -> str:
    """``a`` (autenticação), ``s`` (sequência), ``L1`` … ``L4`` (laudos das seções)."""
    return SIGLAS_DAS_PISTAS.get(pista, "L" + pista.rsplit("_", 1)[-1])


def detalhe_do_estado(estado: Estado) -> str:
    """Pistas e créditos em forma curta: ``a · 4cr``; ``∅`` sem pistas."""
    pistas = " ".join(sigla_da_pista(p) for p in sorted(estado.pistas)) or "∅"
    return f"{pistas} · {estado.creditos}cr"


def rotulo_do_estado(estado: Estado) -> str:
    """Estado em uma linha, para a fila e a pilha: ``H a · 4cr``."""
    return f"{estado.posicao} {detalhe_do_estado(estado)}"


def desenhar_arvore_de_busca(q: QuadroDaBusca, descricao: str = "Árvore de busca"):
    """SVG da árvore até o passo do quadro, com o nó expandido, os novos, os que esperam na
    fronteira e, no último passo, o caminho da solução em destaque."""
    filhos: dict[int, list[NoDeBusca]] = {}
    for no in q.arvore[1:]:
        filhos.setdefault(id(no.pai), []).append(no)
    linhas: dict[int, float] = {}
    total = _posicionar(q.arvore[0], 0, filhos, linhas)
    maior_detalhe = max(len(detalhe_do_estado(no.estado)) for no in q.arvore)
    largura_no = max(LARGURA_MINIMA, maior_detalhe * LARGURA_CARACTERE + FOLGA)

    def x(no: NoDeBusca) -> float:
        return MARGEM + no.profundidade * (largura_no + ESPACO_X)

    def y(no: NoDeBusca) -> float:
        return MARGEM + linhas[id(no)] * ESPACO_Y

    novos = {id(n) for n in q.novos}
    solucao = {id(n) for n in q.solucao}
    na_fronteira = set(q.fronteira)
    atual = id(q.atual) if q.atual is not None else None

    ligacoes, desenhos = [], []
    for no in q.arvore:
        if no.pai is not None:
            classes = ["ligacao"]
            if id(no) in novos:
                classes.append("nova")
            if id(no) in solucao:
                classes.append("solucao")
            ligacoes.append(Line(x1=x(no.pai) + largura_no, y1=y(no.pai) + ALTURA_NO / 2,
                                 x2=x(no), y2=y(no) + ALTURA_NO / 2, cls=" ".join(classes)))
        classes = ["no-busca"]
        if id(no) == atual:
            classes.append("atual")
        elif id(no) in novos:
            classes.append("novo")
        elif no.estado in na_fronteira:
            classes.append("fronteira")
        if id(no) in solucao:
            classes.append("solucao")
        dica = (f"{no.acao} → " if no.acao else "") + formatar_estado(no.estado)
        desenhos.append(G(
            NotStr(f"<title>{_escapar(dica)}</title>"),
            Rect(x=x(no), y=y(no), width=largura_no, height=ALTURA_NO, rx=4),
            Text(no.estado.posicao, x=x(no) + largura_no / 2, y=y(no) + 11, cls="posicao"),
            Text(detalhe_do_estado(no.estado), x=x(no) + largura_no / 2, y=y(no) + 24, cls="detalhe"),
            cls=" ".join(classes),
            data_flip=f"busca:{formatar_estado(no.estado)}",
        ))
    profundidade = max(no.profundidade for no in q.arvore)
    largura = round(MARGEM * 2 + (profundidade + 1) * largura_no + profundidade * ESPACO_X)
    altura = round(MARGEM * 2 + (total - 1) * ESPACO_Y + ALTURA_NO)
    return Svg(*ligacoes, *desenhos, width=largura, height=altura, viewBox=f"0 0 {largura} {altura}",
               cls="arvore-busca", role="img", aria_label=descricao)


def _posicionar(no: NoDeBusca, proxima: int, filhos: dict[int, list[NoDeBusca]], linhas: dict[int, float]) -> int:
    """Atribui a linha de cada nó da subárvore a partir de ``proxima``; devolve a próxima livre."""
    descendentes = filhos.get(id(no), [])
    if not descendentes:
        linhas[id(no)] = proxima
        return proxima + 1
    for filho in descendentes:
        proxima = _posicionar(filho, proxima, filhos, linhas)
    linhas[id(no)] = (linhas[id(descendentes[0])] + linhas[id(descendentes[-1])]) / 2
    return proxima


def _escapar(texto: str) -> str:
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
