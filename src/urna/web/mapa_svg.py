"""Desenho do mapa em SVG, gerado no servidor (Fases 3 e 5).

Os vértices dos mapas do jogo ficam em posições fixas, iguais aos diagramas de docs/02-regras.md;
os mapas do editor são dispostos em camadas pela distância (em canais) a partir da partida. Vizinhos
alcançáveis são clicáveis (htmx); a mesma ação também existe como botão abaixo do mapa, para
funcionar sem JavaScript.
"""

from __future__ import annotations

import json

from fasthtml.common import NotStr
from fasthtml.svg import Circle, G, Line, Svg, Text

from urna.core.busca import BuscaEmLargura, ProblemaNoGrafo
from urna.core.grafo import Grafo
from urna.game.navegacao import NavegacaoNoMapa
from urna.web.componentes import ALVO, nome_da_pista

ESPACO_X, ESPACO_Y, MARGEM, RAIO = 160, 120, 70, 22
LARGURA_LETRA, FOLGA_LATERAL = 6.6, 8  # rótulos de 11,5 px; folga entre o texto e a borda do mapa

POSICOES_FASE3 = {
    "A": (0, 0), "B": (1, 0), "H": (2, 0), "F": (3, 0),
    "C": (0, 1.3), "D": (2, 1.3),
    "E": (0, 2.4), "G": (2, 2.4),
}  # fmt: skip

POSICOES_FASE5 = {
    "S1": (1, 0), "RN": (2, 0), "S2": (3, 0),
    "A": (0, 1), "RO": (1, 1), "H": (2, 1), "RL": (3, 1), "F": (4, 1),
    "B": (0, 2), "S3": (1, 2), "RS": (2, 2), "S4": (3, 2),
}  # fmt: skip


def posicoes_para(grafo: Grafo, origem: str = "A") -> dict[str, tuple[float, float]]:
    """Posições fixas quando todos os sistemas pertencem a um mapa do jogo; senão, em camadas."""
    ids = {v.id for v in grafo.vertices()}
    if "RO" in ids and ids <= POSICOES_FASE5.keys():
        return POSICOES_FASE5
    if ids <= POSICOES_FASE3.keys():
        return POSICOES_FASE3
    return posicoes_em_camadas(grafo, origem)


def posicoes_em_camadas(grafo: Grafo, origem: str) -> dict[str, tuple[float, float]]:
    """Coluna = distância em canais a partir da partida (BFS própria); cada coluna centrada na
    vertical, na ordem em que a BFS encontrou os sistemas. Os inalcançáveis ficam numa última
    coluna, para o autor do mapa vê-los."""
    distancia = {}
    if origem in grafo:
        percurso = BuscaEmLargura().executar(ProblemaNoGrafo(grafo, origem))
        distancia = {no.estado: no.profundidade for no in percurso.arvore}
    ultima = max(distancia.values(), default=-1) + 1
    colunas: dict[int, list[str]] = {}
    for vertice in grafo.vertices():
        colunas.setdefault(distancia.get(vertice.id, ultima), [])
    for id_vertice in [*distancia, *(v.id for v in grafo.vertices() if v.id not in distancia)]:
        colunas[distancia.get(id_vertice, ultima)].append(id_vertice)
    maior = max(len(ids) for ids in colunas.values())
    posicoes = {}
    for coluna, ids in sorted(colunas.items()):
        inicio = (maior - len(ids)) / 2
        for i, id_vertice in enumerate(ids):
            posicoes[id_vertice] = (coluna, inicio + i)
    return posicoes


def desenhar_mapa(navegacao: NavegacaoNoMapa, url_mover: str, mostrar_pistas: bool, clicavel: bool = True):
    """``clicavel=False`` desenha o mapa só para consulta (Fase 4), sem vizinhos para mover."""
    grafo = navegacao.grafo
    posicoes = posicoes_para(grafo, navegacao.inicial.posicao)
    pixel = {v: (MARGEM + x * ESPACO_X, MARGEM + y * ESPACO_Y) for v, (x, y) in posicoes.items()}
    largura = MARGEM * 2 + max(x for x, _ in posicoes.values()) * ESPACO_X
    altura = MARGEM * 2 + max(y for _, y in posicoes.values()) * ESPACO_Y

    caminho = navegacao.caminho
    percorridos = {frozenset(par) for par in zip(caminho, caminho[1:])}
    visitados = set(caminho)
    atual = navegacao.estado.posicao
    vizinhos = set() if navegacao.chegou or not clicavel else set(grafo.vizinhos(atual))

    canais = []
    for vertice in grafo.vertices():
        for vizinho in grafo.vizinhos(vertice.id):
            if vertice.id < vizinho:
                (x1, y1), (x2, y2) = pixel[vertice.id], pixel[vizinho]
                classe = "canal percorrido" if frozenset((vertice.id, vizinho)) in percorridos else "canal"
                canais.append(Line(x1=x1, y1=y1, x2=x2, y2=y2, cls=classe))

    sistemas, esquerda, direita = [], 0.0, float(largura)
    for vertice in grafo.vertices():
        x, y = pixel[vertice.id]
        classes = ["sistema"]
        if vertice.id == atual:
            classes.append("atual")
        elif vertice.id in vizinhos:
            classes.append("vizinho")
        if vertice.id in visitados:
            classes.append("visitado")
        rotulos = [vertice.nome]
        partes = [
            Circle(cx=x, cy=y, r=RAIO),
            Text(vertice.id, x=x, y=y, cls="sigla"),
            Text(vertice.nome, x=x, y=y + RAIO + 14, cls="nome"),
        ]
        if vertice.exige:
            liberada = vertice.exige <= navegacao.estado.pistas
            exige = ", ".join(nome_da_pista(p) for p in sorted(vertice.exige))
            rotulos.append(("✓ " if liberada else "🔒 ") + exige)
            partes.append(Text(rotulos[-1], x=x, y=y - RAIO - 8, cls="porta liberada" if liberada else "porta"))
        elif mostrar_pistas and vertice.pista:
            rotulos.append(nome_da_pista(vertice.pista))
            partes.append(Text(rotulos[-1], x=x, y=y - RAIO - 8, cls="porta liberada"))
        atributos = {}
        if vertice.id in vizinhos:
            atributos = {
                "hx_post": url_mover, "hx_vals": json.dumps({"destino": vertice.id}),
                "hx_target": ALVO, "hx_swap": "outerHTML",
            }
            partes.insert(0, NotStr(f"<title>Mover para {vertice.nome}</title>"))
        sistemas.append(G(*partes, cls=" ".join(classes), **atributos))
        # rótulos centralizados no sistema: a borda do mapa cresce para nenhum ficar cortado
        meio = max(len(r) for r in rotulos) * LARGURA_LETRA / 2
        esquerda, direita = min(esquerda, x - meio - FOLGA_LATERAL), max(direita, x + meio + FOLGA_LATERAL)

    caixa = f"{round(esquerda)} 0 {round(direita - esquerda)} {altura}"
    return Svg(*canais, *sistemas, viewBox=caixa, cls="mapa", role="img",
               aria_label="Mapa da rede de auditoria")
