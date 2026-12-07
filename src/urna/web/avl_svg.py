"""Desenho da árvore AVL do cofre em SVG, gerado no servidor (Fase 4).

Cada nó mostra a chave em forma curta (ex.: ``Ha4`` = posição H, pista de autenticação,
4 créditos) e, embaixo, a altura e o fator de balanceamento (``h3 -1``); a chave completa aparece
ao passar o mouse. Nós podem ser destacados: inseridos no último passo, encontrados como repetido ou
colisão, envolvidos em rotação, ou no caminho de uma consulta.

Posição horizontal: folhas ocupam colunas consecutivas e cada nó fica no meio dos filhos (um nó
com um só filho ganha uma coluna própria). Nós da mesma profundidade nunca se sobrepõem, e a
árvore fica mais estreita do que com uma coluna por nó.
"""

from __future__ import annotations

from fasthtml.common import NotStr
from fasthtml.svg import G, Line, Rect, Svg, Text

from urna.core.avl import Instantaneo
from urna.core.cofre import Classificacao
from urna.web.componentes import formatar_chave

LARGURA_CARACTERE, LARGURA_CARACTERE_MENOR, FOLGA = 6.7, 5.4, 8  # fontes de 11 px e 8,5 px
ALTURA_NO, ESPACO_Y, MARGEM, ENTRE_NOS = 22, 52, 12, 7

CLASSE_DA_RESPOSTA = {
    Classificacao.NOVO: "novo",
    Classificacao.REPETIDO: "repetido",
    Classificacao.COLISAO: "colisao",
}


def rotulo_curto(chave) -> str:
    """Chave em forma curta, sem espaços: conjuntos viram iniciais (``a`` = autenticação; ``∅`` =
    vazio). Ex.: ``("H", ("autenticacao",), 4)`` → ``Ha4``."""
    partes = []
    for valor in chave if isinstance(chave, tuple) else (chave,):
        if isinstance(valor, tuple):
            partes.append("".join(str(v)[0] for v in valor) or "∅")
        else:
            partes.append(str(valor))
    return "".join(partes)


def rotulo_balanceamento(no: Instantaneo) -> str:
    return f"h{no.altura} {no.fator_balanceamento:+d}"


def desenhar_avl(raiz: Instantaneo | None, respostas: dict | None = None, rotacionados=(),
                 caminho=(), descricao: str = "Árvore AVL do cofre"):
    """SVG da árvore. ``respostas``: chave → Classificacao; ``rotacionados``: chaves dos nós
    desbalanceados que sofreram rotação; ``caminho``: chaves visitadas em uma consulta."""
    if raiz is None:
        return Svg(Text("(cofre vazio)", x=MARGEM, y=MARGEM + 14, cls="avl-vazia"),
                   width=160, height=40, cls="avl", role="img", aria_label=descricao)
    respostas = respostas or {}
    nos = list(_percorrer(raiz))
    largura_no = max(len(rotulo_curto(n.chave)) for n, _ in nos) * LARGURA_CARACTERE + FOLGA
    largura_balanco = max(len(rotulo_balanceamento(n)) for n, _ in nos) * LARGURA_CARACTERE_MENOR
    coluna = max(largura_no, largura_balanco) + ENTRE_NOS

    colunas: dict[int, float] = {}
    total = _posicionar(raiz, 0, colunas)
    x_de = {id(n): MARGEM + colunas[id(n)] * coluna + coluna / 2 for n, _ in nos}
    y_de = {id(n): MARGEM + d * ESPACO_Y + ALTURA_NO / 2 for n, d in nos}
    largura = MARGEM * 2 + total * coluna
    altura = MARGEM * 2 + max(d for _, d in nos) * ESPACO_Y + ALTURA_NO + 12
    no_caminho = set(caminho)

    ligacoes, desenhos = [], []
    for no, _ in nos:
        x, y = x_de[id(no)], y_de[id(no)]
        for filho in (no.esquerda, no.direita):
            if filho is not None:
                classe = "ligacao caminho" if no.chave in no_caminho and filho.chave in no_caminho else "ligacao"
                ligacoes.append(Line(x1=x, y1=y, x2=x_de[id(filho)], y2=y_de[id(filho)], cls=classe))
        classes = ["no-avl"]
        if no.chave in respostas:
            classes.append(CLASSE_DA_RESPOSTA[respostas[no.chave]])
        if no.chave in rotacionados:
            classes.append("rotacao")
        if no.chave in no_caminho:
            classes.append("caminho")
        dica = f"chave {formatar_chave(no.chave)} · altura {no.altura} · FB {no.fator_balanceamento:+d}"
        desenhos.append(G(
            NotStr(f"<title>{_escapar(dica)}</title>"),
            Rect(x=x - largura_no / 2, y=y - ALTURA_NO / 2, width=largura_no, height=ALTURA_NO, rx=4),
            Text(rotulo_curto(no.chave), x=x, y=y, cls="rotulo"),
            Text(rotulo_balanceamento(no), x=x, y=y + ALTURA_NO / 2 + 10, cls="balanco"),
            cls=" ".join(classes),
            data_flip=f"avl:{formatar_chave(no.chave)}",
        ))
    return Svg(*ligacoes, *desenhos, width=round(largura), height=round(altura),
               viewBox=f"0 0 {round(largura)} {round(altura)}", cls="avl", role="img", aria_label=descricao)


def _percorrer(no: Instantaneo, profundidade: int = 0):
    yield no, profundidade
    for filho in (no.esquerda, no.direita):
        if filho is not None:
            yield from _percorrer(filho, profundidade + 1)


def _posicionar(no: Instantaneo, proxima: int, colunas: dict[int, float]) -> int:
    """Atribui a coluna de cada nó da subárvore a partir de ``proxima``; devolve a próxima livre."""
    if no.esquerda is not None and no.direita is not None:
        proxima = _posicionar(no.esquerda, proxima, colunas)
        proxima = _posicionar(no.direita, proxima, colunas)
        colunas[id(no)] = (colunas[id(no.esquerda)] + colunas[id(no.direita)]) / 2
        return proxima
    if no.esquerda is not None:
        proxima = _posicionar(no.esquerda, proxima, colunas)
    colunas[id(no)] = proxima
    proxima += 1
    if no.direita is not None:
        proxima = _posicionar(no.direita, proxima, colunas)
    return proxima


def _escapar(texto: str) -> str:
    return texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
