"""Busca passo a passo (bônus, seção 18): a árvore de busca crescendo, com a fila da BFS, a pilha
da DFS ou a fila de prioridade do A*, no relatório da Fase 5 e no Resolver.

O visualizador não guarda nada na sessão: o cenário (pelas seções exigidas), o algoritmo e o passo
vão no endereço (``/busca?secoes=1,4&algoritmo=dfs&passo=7``). A cada clique o servidor refaz a
busca, de poucos milissegundos, e devolve o quadro; o htmx troca só o visualizador.
"""

from __future__ import annotations

from fasthtml.common import (
    H3,
    A,
    APIRouter,
    Button,
    Div,
    Li,
    Option,
    P,
    Select,
    Span,
    Ul,
)

from urna.core.estado import Estado
from urna.game.busca_passo_a_passo import BuscaPassoAPasso, QuadroDaBusca
from urna.game.solver import Cenario
from urna.web.busca_svg import desenhar_arvore_de_busca, rotulo_do_estado
from urna.web.componentes import formatar_estado, mensagem, nome_da_pista, pagina

rotas = APIRouter()

ROTULOS = {"bfs": "BFS", "dfs": "DFS", "aestrela": "A*"}  # chave usada no endereço → nome na tela
SALTO = 10  # passos do botão "+10"

LEGENDA = (
    ("atual", "explorando", "a situação que a busca está expandindo neste passo"),
    ("novo", "nova", "descoberta neste passo"),
    ("fronteira", "na fronteira", "descoberta, esperando a vez (BFS e A*) ou no caminho atual (DFS)"),
    ("", "explorada", "já expandida em um passo anterior"),
    ("solucao", "solução", "no último passo: o caminho até o Centro de Validação"),
)

VELOCIDADES = (("Lenta", 2000), ("Normal", 1000), ("Rápida", 400))  # ms por passo na reprodução automática


def id_do_visualizador(cenario: Cenario) -> str:
    return "busca-" + ("-".join(map(str, cenario.secoes)) or "fase3")


def endereco(cenario: Cenario, algoritmo: str, passo: int) -> str:
    return f"/busca?secoes={','.join(map(str, cenario.secoes))}&algoritmo={algoritmo}&passo={passo}"


def visualizador_de_busca(cenario: Cenario, algoritmo: str = "bfs", passo: int = 0):
    """O visualizador com o quadro inicial; os botões trocam só o seu conteúdo."""
    alvo = id_do_visualizador(cenario)
    return Div(
        H3("A busca passo a passo"),
        P("Veja a árvore de busca crescer: a cada passo, a busca expande uma situação e descobre as "
          "vizinhas. A BFS guarda as descobertas numa fila e avança em níveis; a DFS segue um caminho "
          "até o fim (pilha da recursão) e volta quando ele não leva ao destino; o A* tira sempre da "
          "fila de prioridade a situação de menor nota f = g + h (já gasto + estimativa do que falta).",
          cls="apagado"),
        Div(quadro_da_busca(cenario, algoritmo, passo), id=alvo, data_player=alvo),
        cls="painel visualizador-busca",
    )


def quadro_da_busca(cenario: Cenario, algoritmo: str, passo: int):
    busca = BuscaPassoAPasso(cenario, algoritmo)
    q = busca.quadro(passo)
    anterior = busca.quadro(q.passo - 1) if q.passo else None
    return Div(
        controles(cenario, q),
        Div(Ul(*[Li(Span(nome, cls=f"amostra-busca {classe}".strip()), " ", explicacao)
                 for classe, nome, explicacao in LEGENDA], cls="legenda-avl"),
            fronteira(q, anterior, busca), cls="contadores-legenda"),
        narracao(q, busca),
        Div(desenhar_arvore_de_busca(q, f"Árvore de busca da {ROTULOS[algoritmo]} no passo {q.passo}"),
            cls="arvore-rolavel", tabindex="0", data_rolar_ate=".no-busca.atual, .no-busca.novo"),
    )


def controles(cenario: Cenario, q: QuadroDaBusca):
    alvo = "#" + id_do_visualizador(cenario)

    def botao(rotulo: str, algoritmo: str, passo: int, classe: str = "", **extras):
        url = endereco(cenario, algoritmo, passo)
        return A(rotulo, href=url, hx_get=url, hx_target=alvo, hx_swap="innerHTML",
                 cls=f"botao {classe}".strip(), **extras)

    algoritmos = [botao(rotulo, a, 0, "escolhido" if a == q.algoritmo else "",
                        aria_current="true" if a == q.algoritmo else None) for a, rotulo in ROTULOS.items()]
    avancar = [] if q.terminou else [
        botao("Próximo passo", q.algoritmo, q.passo + 1, "principal", data_proximo="1"),
        botao(f"+{SALTO} passos", q.algoritmo, q.passo + SALTO),
        botao("Executar tudo", q.algoritmo, q.total),
    ]
    recomecar = [botao("Recomeçar", q.algoritmo, 0)] if q.passo else []
    return Div(
        Div(*algoritmos, cls="alternador", role="group", aria_label="Algoritmo"),
        *avancar, *(reproducao() if not q.terminou else []), *recomecar,
        Span(f"passo {q.passo} de {q.total} · {len(q.arvore)} nós na árvore", cls="apagado mono"),
        cls="controles",
    )


def reproducao():
    """Botão e velocidade da reprodução automática: ocultos até o JavaScript (animacoes.js) exibi-los."""
    return [
        Button("▶ Reproduzir", type="button", data_reproduzir="1", hidden=True, aria_pressed="false"),
        Select(*[Option(f"{nome}", value=str(ms), selected=ms == 1000) for nome, ms in VELOCIDADES],
               data_velocidade="1", hidden=True, aria_label="Velocidade da reprodução", cls="velocidade"),
    ]


def fronteira(q: QuadroDaBusca, anterior: QuadroDaBusca | None, busca: BuscaPassoAPasso):
    """A fila da BFS (frente à esquerda), a pilha da recursão da DFS (topo em cima) ou a fila de
    prioridade do A* (em ordem de saída, com a nota de cada situação), com o que entrou destacado e
    o que saiu encolhendo, como as estruturas da Fase 2."""
    novos = {n.estado for n in q.novos}
    if q.algoritmo == "aestrela":
        itens = [item(e, "próxima" if i == 0 else "", e in novos and q.passo > 0, nota=texto_da_nota(busca, e))
                 for i, e in enumerate(q.fronteira)]
        if q.atual is not None:
            itens.insert(0, item(q.atual.estado, "saiu", saindo=True, nota=texto_da_nota(busca, q.atual.estado)))
        return Div(H3("Fila de prioridade (menor f = g + h sai primeiro)"), estrutura(itens, "fila"),
                   cls="fronteira-busca")
    if q.algoritmo == "bfs":
        itens = [item(e, "frente" if i == 0 else "", e in novos and q.passo > 0) for i, e in enumerate(q.fronteira)]
        if q.atual is not None:
            itens.insert(0, item(q.atual.estado, "saiu", saindo=True))
        return Div(H3("Fila (frente → fim)"), estrutura(itens, "fila"), cls="fronteira-busca")
    pilha = list(reversed(q.fronteira))  # topo primeiro
    itens = [item(e, "topo" if i == 0 else "", i == 0 and q.passo > 0) for i, e in enumerate(pilha)]
    if anterior is not None:
        comum = 0
        while (comum < min(len(anterior.fronteira), len(q.fronteira))
               and anterior.fronteira[comum] == q.fronteira[comum]):
            comum += 1
        voltou = list(reversed(anterior.fronteira[comum:]))  # chamadas que terminaram (backtracking)
        itens[0:0] = [item(e, "voltou", saindo=True) for e in voltou]
    return Div(H3("Pilha da recursão (topo em cima)"), estrutura(itens, "pilha"), cls="fronteira-busca")


def texto_da_nota(busca: BuscaPassoAPasso, estado: Estado) -> str:
    g, h = busca.nota(estado)
    if h == float("inf"):
        return f"f = {g} + ∞"
    return f"f = {g} + {h:g} = {g + h:g}"


def item(estado: Estado, marcador: str, chegou: bool = False, saindo: bool = False, nota: str = ""):
    classes = "item" + (" chegou" if chegou else "") + (" saindo" if saindo else "")
    rotulo = rotulo_do_estado(estado) + (f"  ·  {nota}" if nota else "")
    return Div(Span(marcador, cls="marcador") if marcador else "",
               Span(rotulo, cls="cartao estado", title=formatar_estado(estado)),
               cls=classes, aria_hidden="true" if saindo else None,
               data_flip=None if saindo else f"estado:{formatar_estado(estado)}")


def estrutura(itens, tipo: str):
    if not itens:
        return Span("vazia", cls="vazio")
    if tipo == "fila":
        separados = []
        for i, it in enumerate(itens):
            if i:
                separados.append(Span("←", cls="seta"))
            separados.append(it)
        itens = separados
    return Div(*itens, cls=f"estrutura animada {tipo}")


def narracao(q: QuadroDaBusca, busca: BuscaPassoAPasso):
    """O que aconteceu no passo, em palavras."""
    if q.atual is None:
        onde = {"bfs": "A BFS começa com a situação inicial", "dfs": "A DFS começa com a situação inicial",
                "aestrela": "O A* começa com a situação inicial"}[q.algoritmo]
        estrutura_ = {"bfs": "na fila", "dfs": "na pilha", "aestrela": "na fila de prioridade"}[q.algoritmo]
        texto = f"{onde}, {formatar_estado(q.arvore[0].estado)}, {estrutura_}. Clique em Próximo passo."
        return P(texto, cls="narracao")
    novas = [n for n in q.novos if n is not q.atual]
    descobertas = (f"descobre {len(novas)} {'situação nova' if len(novas) == 1 else 'situações novas'}: "
                   + ", ".join(rotulo_do_estado(n.estado) for n in novas)
                   if novas else "não descobre nenhuma situação nova (vizinhos já vistos ou sem créditos)")
    if q.algoritmo == "aestrela":
        texto = (f"Passo {q.passo}: o A* tira {formatar_estado(q.atual.estado)} da fila de prioridade, por ter a "
                 f"menor nota ({texto_da_nota(busca, q.atual.estado)}), e {descobertas}.")
    elif q.algoritmo == "bfs":
        texto = f"Passo {q.passo}: a BFS tira {formatar_estado(q.atual.estado)} da frente da fila e {descobertas}."
    else:
        texto = (f"Passo {q.passo}: a DFS entra em {formatar_estado(q.atual.estado)} "
                 f"(profundidade {q.atual.profundidade}) e {descobertas}.")
    partes = [P(texto, cls="narracao")]
    if q.terminou:
        r = busca.resultado
        if r.encontrou:
            rota = " → ".join([busca.cenario.inicial.posicao, *r.acoes])
            partes.append(mensagem(f"Chegou ao Centro de Validação em {q.total} passos: rota {rota}, "
                                   f"{r.custo} travessias, {len(q.arvore)} situações descobertas.", "ok"))
        else:
            exigidas = ", ".join(nome_da_pista(p) for p in sorted(busca.cenario.grafo.vertice("F").exige))
            partes.append(mensagem(f"A busca esgotou as situações sem chegar ao destino (exige {exigidas}).",
                                   "alerta"))
    return Div(*partes)


@rotas("/busca")
def get(request, secoes: str = "", algoritmo: str = "bfs", passo: int = 0):
    try:
        cenario = Cenario.pelas_secoes(int(s) for s in secoes.split(",") if s.strip())
    except ValueError:
        return mensagem("Cenário inválido.", "erro")
    if algoritmo not in ROTULOS:
        algoritmo = "bfs"
    if request.headers.get("HX-Request"):
        return quadro_da_busca(cenario, algoritmo, passo)
    # Sem JavaScript, o link abre uma página só com o visualizador
    return pagina("Busca passo a passo",
                  Div(Div(quadro_da_busca(cenario, algoritmo, passo), id=id_do_visualizador(cenario),
                          data_player=id_do_visualizador(cenario)),
                      cls="painel visualizador-busca"))
