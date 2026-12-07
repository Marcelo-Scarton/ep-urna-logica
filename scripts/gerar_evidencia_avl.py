"""Gera a evidência da AVL pedida na seção 8.3 do enunciado: docs/06-evidencia-avl.md e as figuras
em docs/figuras/.

Uso: ``uv run python scripts/gerar_evidencia_avl.py``

Tudo sai da árvore real (``core/avl.py``), com o registro de eventos ligado; nada é desenhado à mão:

1. Exemplo do jogo: as chaves das situações na ordem em que a BFS da Fase 3 as descobre. A terceira
   já provoca uma rotação, desenhada antes e depois. Depois, uma busca por uma chave existente e
   outra por uma inexistente, com o caminho percorrido em destaque.
2. As quatro rotações (LL, RR, LR, RL), cada uma provocada por uma sequência curta de inserções.

As figuras reaproveitam o desenho da Fase 4 (``web/avl_svg.py``), com o estilo embutido no SVG para
abrirem fora do jogo (PDF e GitHub).
"""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

from urna.core.avl import ArvoreAVL, Instantaneo
from urna.core.busca import BuscaEmLargura
from urna.game.solver import Cenario
from urna.web.avl_svg import desenhar_avl
from urna.web.componentes import formatar_chave

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "docs"
FIGURAS = DOCS / "figuras"

ESTILO_SVG = """<style>
.ligacao { stroke: #c4ccd7; stroke-width: 1.5; }
.ligacao.caminho { stroke: #1d4e89; stroke-width: 3; }
.no-avl rect { fill: #ffffff; stroke: #b8c2cf; stroke-width: 1.5; }
.rotulo { fill: #1b2430; font-family: Menlo, Consolas, monospace; font-size: 11px; font-weight: 600;
          text-anchor: middle; dominant-baseline: central; }
.balanco { fill: #5b6675; font-family: Menlo, Consolas, monospace; font-size: 8.5px; text-anchor: middle; }
.no-avl.rotacao rect { fill: #fff6e0; stroke: #e0a93b; stroke-width: 3; }
.no-avl.caminho rect { fill: #e8f0fa; stroke: #1d4e89; stroke-width: 2.5; }
</style>"""

ROTACOES = [  # (sequência de inserções, rotação esperada, explicação)
    ([30, 20, 10], ArvoreAVL.SIMPLES_DIREITA,
     "10 entra à esquerda de 20, que está à esquerda de 30: o 30 fica com FB +2 e o filho, +1 (esquerda-esquerda)."),
    ([10, 20, 30], ArvoreAVL.SIMPLES_ESQUERDA,
     "30 entra à direita de 20, que está à direita de 10: o 10 fica com FB −2 e o filho, −1 (direita-direita)."),
    ([30, 10, 20], ArvoreAVL.DUPLA_ESQUERDA_DIREITA,
     ("20 entra à direita de 10, que está à esquerda de 30: o 30 fica com FB +2 e o filho, −1 (esquerda-direita). "
     "Primeiro o 10 gira à esquerda, depois o 30 gira à direita.")),
    ([10, 30, 20], ArvoreAVL.DUPLA_DIREITA_ESQUERDA,
     ("20 entra à esquerda de 30, que está à direita de 10: o 10 fica com FB −2 e o filho, +1 (direita-esquerda). "
     "Primeiro o 30 gira à direita, depois o 10 gira à esquerda.")),
]

SIGLAS = {"(LL)": "ll", "(RR)": "rr", "(LR)": "lr", "(RL)": "rl"}


def salvar_svg(nome: str, raiz: Instantaneo | None, descricao: str, rotacionados=(), caminho=()) -> str:
    """Grava a figura e devolve o caminho relativo a docs/, para usar no Markdown."""
    svg = desenhar_avl(raiz, rotacionados=rotacionados, caminho=caminho, descricao=descricao).__html__()
    svg = re.sub(r'\sclass="avl"', "", svg, count=1)
    svg = re.sub(r'\sdata-flip="[^"]*"', "", svg)
    svg = svg.replace("viewbox=", "viewBox=", 1)  # arquivo SVG avulso é XML: atributos diferenciam maiúsculas
    if "xmlns=" not in svg.split(">", 1)[0]:
        svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    svg = re.sub(r"(<svg[^>]*>)", lambda m: m[1] + ESTILO_SVG, svg, count=1)
    FIGURAS.mkdir(exist_ok=True)
    (FIGURAS / f"{nome}.svg").write_text(svg, encoding="utf-8")
    return f"figuras/{nome}.svg"


def so_o_caminho(no: Instantaneo | None, caminho: list) -> Instantaneo | None:
    """A árvore reduzida ao caminho da busca: cada nó do caminho mantém os dois filhos, mas o filho
    que a busca não tomou aparece sem descendentes. Mostra a decisão em cada nível sem as 67 chaves."""
    if no is None:
        return None
    if no.chave not in caminho:
        return replace(no, esquerda=None, direita=None)
    return replace(no, esquerda=so_o_caminho(no.esquerda, caminho), direita=so_o_caminho(no.direita, caminho))


def chaves_da_bfs_da_fase3() -> list:
    problema = Cenario.mapa_da_fase3().problema()
    return [problema.chave(no.estado) for no in BuscaEmLargura().executar(problema).arvore]


def exemplo_do_jogo() -> list[str]:
    chaves = chaves_da_bfs_da_fase3()
    arvore = ArvoreAVL(registrar_eventos=True)
    inseridas = []
    for chave in chaves:
        arvore.inserir(chave)
        inseridas.append(chave)
        if arvore.eventos:
            break
    evento = arvore.eventos[0]
    antes = salvar_svg("avl-jogo-antes", evento.antes, "Cofre antes da rotação", rotacionados=[evento.chave])
    depois = salvar_svg("avl-jogo-depois", evento.depois, "Cofre depois da rotação", rotacionados=[evento.chave])

    for chave in chaves[len(inseridas):]:  # o cofre continua recebendo as situações da BFS
        arvore.inserir(chave)
    existente = ("C", ("autenticacao",), 1)
    inexistente = ("F", (), 6)  # chegar a F sem gastar créditos e sem a credencial é impossível
    achou, nao_achou = arvore.buscar(existente), arvore.buscar(inexistente)
    assert achou.encontrado and not nao_achou.encontrado
    busca_sim = salvar_svg("avl-busca-existente", so_o_caminho(arvore.instantaneo(), achou.caminho),
                           "Busca por chave existente", caminho=achou.caminho)
    busca_nao = salvar_svg("avl-busca-inexistente", so_o_caminho(arvore.instantaneo(), nao_achou.caminho),
                           "Busca por chave inexistente", caminho=nao_achou.caminho)

    def chave(c) -> str:
        return f"`{formatar_chave(c)}`"

    return [
        "## Evidência da AVL no cofre da Fase 4",
        "",
        "A chave de cada situação é a tupla `(posição, pistas, créditos)`, comparada componente a componente "
        "(primeiro a posição, em ordem alfabética). A BFS no mapa da Fase 3 descobre as situações nesta ordem: "
        + ", ".join(chave(c) for c in inseridas) + ". "
        f"Elas são crescentes, então a terceira entra à direita da direita: o nó {chave(evento.chave)} fica "
        f"com fator de balanceamento −2 e o cofre faz uma **rotação {evento.tipo}**.",
        "",
        ("Cada nó mostra a chave curta (`A∅6` = posição A, sem pistas, 6 créditos), a altura e o fator de "
        "balanceamento (FB = altura da esquerda − altura da direita). Em amarelo, o nó desbalanceado."),
        "",
        "| Antes da rotação | Depois da rotação |",
        "|---|---|",
        f"| ![Cofre antes da rotação]({antes}) | ![Cofre depois da rotação]({depois}) |",
        "",
        (f"Ao fim da exploração o cofre guarda {len(arvore)} situações, com altura {arvore.altura} e "
        f"{arvore.total_rotacoes} rotações. As buscas descem da raiz comparando a chave procurada com a de cada "
        "nó (menor: esquerda; maior: direita). As figuras mostram só o caminho percorrido, em azul, e em "
        "cada nó o outro filho, que a busca descartou sem visitar (com a altura e o FB da subárvore inteira)."),
        "",
        f"**Busca por uma chave existente**, {chave(existente)} (estar em C com a credencial e 1 crédito): "
        f"**encontrada** depois de {len(achou.caminho)} comparações, pelo caminho "
        + " → ".join(chave(c) for c in achou.caminho) + ".",
        "",
        f"![Busca por chave existente]({busca_sim})",
        "",
        f"**Busca por uma chave inexistente**, {chave(inexistente)} (estar em F sem a credencial e sem gastar "
        f"créditos, situação impossível): **não encontrada** depois de {len(nao_achou.caminho)} comparações; a "
        "busca para quando o próximo filho não existe. Caminho: "
        + " → ".join(chave(c) for c in nao_achou.caminho) + ".",
        "",
        f"![Busca por chave inexistente]({busca_nao})",
        "",
    ]


def quatro_rotacoes() -> list[str]:
    linhas = [
        "## Evidência da AVL: as quatro rotações",
        "",
        "Sequências curtas de inserção que provocam cada caso, com a árvore real antes e depois.",
        "",
        "| Inserções | Rotação | Antes | Depois |",
        "|---|---|---|---|",
    ]
    explicacoes = []
    for sequencia, esperada, explicacao in ROTACOES:
        arvore = ArvoreAVL(registrar_eventos=True)
        for chave in sequencia:
            arvore.inserir(chave)
        [evento] = arvore.eventos
        assert evento.tipo == esperada, (sequencia, evento.tipo)
        sigla = SIGLAS[esperada.split()[-1]]
        antes = salvar_svg(f"avl-{sigla}-antes", evento.antes, f"Antes da rotação {esperada}", [evento.chave])
        depois = salvar_svg(f"avl-{sigla}-depois", evento.depois, f"Depois da rotação {esperada}", [evento.chave])
        linhas.append(f"| {', '.join(map(str, sequencia))} | {esperada} | ![antes]({antes}) | ![depois]({depois}) |")
        explicacoes.append(f"- **{esperada}**: {explicacao}")
    return [*linhas, "", *explicacoes, ""]


def main() -> None:
    texto = [
        "# Evidência da árvore AVL",
        "",
        ("> Gerado por `uv run python scripts/gerar_evidencia_avl.py` a partir da AVL do jogo (`core/avl.py`), "
        "com o registro de rotações ligado. Atende à seção 8.3 do enunciado: inserções que provocam rotação, "
        "árvore antes e depois, busca por chave existente e por chave inexistente."),
        "",
        *exemplo_do_jogo(),
        *quatro_rotacoes(),
    ]
    destino = DOCS / "06-evidencia-avl.md"
    destino.write_text("\n".join(texto), encoding="utf-8")
    print(f"Evidência gravada em {destino} e figuras em {FIGURAS}")


if __name__ == "__main__":
    main()
