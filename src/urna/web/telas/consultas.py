"""Telas fora da campanha: Resolver (modo automático), Resultados e Instruções."""

from __future__ import annotations

from fasthtml.common import (
    H1,
    H2,
    H3,
    A,
    APIRouter,
    Button,
    Details,
    Div,
    Input,
    Label,
    Li,
    Option,
    P,
    Select,
    Span,
    Summary,
    Ul,
)

from urna.core.medicao import MedidorDeDesempenho
from urna.core.resultado import ResultadoAcao
from urna.game.fase5 import Fase5
from urna.game.jogo import Jogo
from urna.game.solver import Cenario, Solver
from urna.web.componentes import formulario, iris, pagina, resultado
from urna.web.narrativa import POR_QUE_BFS_E_DFS, TITULOS_DAS_FASES
from urna.web.paineis import arvore_de_busca, tabela, tabela_solver
from urna.web.sessao import jogos

rotas = APIRouter()

# --- Resolver (modo automático) --------------------------------------------------------------------


def tela_resolver(comparacao=None, aviso: ResultadoAcao | None = None):
    secoes = [Label(Input(type="checkbox", name="secoes", value=s, checked=s in (1, 3)), f"Seção {s}", cls="marcar")
              for s in (1, 2, 3, 4)]
    return pagina(
        "Resolver",
        H1("Resolver — modo automático"),
        iris("Escolha um cenário e eu procuro a rota sozinha, com BFS e com DFS, usando as mesmas "
             "regras e os mesmos estados do modo manual."),
        formulario(
            "/resolver",
            Div(
                Label("Cenário", Select(
                    Option("1 · mapa da Fase 3 (8 sistemas, 6 créditos)", value="1"),
                    Option("2 · mapa da Fase 5, seções marcadas", value="2"),
                    Option("2 · mapa da Fase 5, seções derivadas da seed", value="seed"),
                    name="cenario")),
                cls="linha-form",
            ),
            Div(Span("Seções exigidas (cenário 2):", cls="apagado"), *secoes, cls="linha-form"),
            Div(
                Label("Seed", Input(type="number", name="seed", value=Jogo.SEED_PADRAO)),
                Label("Zona", Select(*[Option(z, value=z) for z in (1, 2, 3)], name="zona")),
                Span("(usadas só na opção \"derivadas da seed\")", cls="apagado"),
                cls="linha-form",
            ),
            Button("Resolver", cls="principal"),
        ),
        resultado(aviso),
        resultado_solver(comparacao) if comparacao else "",
        H2("Por que BFS e DFS?"),
        Ul(*[Li(t) for t in POR_QUE_BFS_E_DFS]),
        P(A("Voltar ao menu", href="/")),
    )


def resultado_solver(comparacao):
    cenario = comparacao.cenario
    exigidas = ", ".join(sorted(cenario.grafo.vertice(cenario.destino).exige)) or "—"
    return Div(
        H2(cenario.nome),
        P(f"Créditos: {cenario.inicial.creditos} · exigências do destino: {exigidas}", cls="apagado mono"),
        tabela_solver(comparacao),
        Details(Summary("Árvore de busca da BFS"), arvore_de_busca(comparacao.bfs)),
        Details(Summary("Árvore de busca da DFS"), arvore_de_busca(comparacao.dfs)),
        Details(
            Summary("Ordem de visita"),
            H3("BFS"), P(" · ".join(e.posicao for e in comparacao.bfs.ordem_visita), cls="mono"),
            H3("DFS"), P(" · ".join(e.posicao for e in comparacao.dfs.ordem_visita), cls="mono"),
        ),
    )


@rotas("/resolver")
def get():
    return tela_resolver()


@rotas("/resolver")
def post(cenario: str = "1", secoes: list[int] = None, seed: int = Jogo.SEED_PADRAO, zona: int = 1):
    if cenario == "1":
        escolhido = Cenario.mapa_da_fase3()
    else:
        if cenario == "seed":
            if not 1 <= zona <= 3:
                return tela_resolver(aviso=ResultadoAcao.recusado("Escolha uma zona de 1 a 3."))
            secoes = Fase5.secoes_da_seed(seed, zona)
        secoes = [s for s in (secoes or []) if 1 <= s <= 4]
        if not secoes:
            return tela_resolver(aviso=ResultadoAcao.recusado("Marque ao menos uma seção para o cenário 2."))
        escolhido = Cenario.mapa_da_fase5(secoes)
    return tela_resolver(Solver().resolver(escolhido))


# --- Resultados ------------------------------------------------------------------------------------


def tela_resultados(session, linhas=None):
    jogo = jogos.obter(session)
    return pagina(
        "Resultados",
        H1("Resultados"),
        H2("Sua partida"),
        progresso(jogo),
        H2("Desempenho das ordenações"),
        iris("Com 15 registros, os três algoritmos levam menos de 1 ms. Para ver a diferença entre "
             "O(n²) e O(n log n), meço lotes maiores: cada algoritmo ordena o mesmo vetor embaralhado, "
             f"{MedidorDeDesempenho.REPETICOES} vezes por tamanho."),
        formulario("/resultados/medir",
                   Button("Medir desempenho", cls="principal"),
                   Span("Medindo… (alguns segundos)", cls="carregando"),
                   hx_indicator="this"),
        tabela_medicao(linhas) if linhas else "",
        P(A("Voltar ao menu", href="/")),
    )


def progresso(jogo: Jogo | None):
    if jogo is None:
        return P("Nenhuma partida em andamento nesta sessão.", cls="apagado")
    linhas = [(f"Fase {n}", TITULOS_DAS_FASES[n], nome, "✓" if fase.selo else "—")
              for n, (nome, fase) in enumerate(zip(Jogo.SELOS, jogo.fases), start=1)]
    extra = [P(A("Ver o relatório da Fase 5", href="/fase5"))] if jogo.fase5.relatorio else []
    return Div(P(f"Analista {jogo.codinome} · seed {jogo.seed}", cls="mono"),
               tabela(("Fase", "Título", "Selo", "Conquistado"), linhas), *extra)


def tabela_medicao(linhas):
    dados = [
        (l.tamanho, f"{l.algoritmo.capitalize()} Sort", f"{l.tempo_medio_ms:.2f}", f"{l.tempo_min_ms:.2f}",
         f"{l.tempo_max_ms:.2f}", l.comparacoes, l.previsao_comparacoes, l.movimentacoes)
        for l in linhas
    ]
    return Div(
        tabela(("n", "Algoritmo", "Média (ms)", "Mín.", "Máx.", "Comparações", "Previsão teórica",
                "Movimentações"), dados),
        P(f"Ambiente: {MedidorDeDesempenho.ambiente()}", cls="apagado mono"),
        P("Previsão: n(n−1)/2 comparações no Bubble (pior caso); n·log₂n nos demais.", cls="apagado"),
    )


@rotas("/resultados")
def get(session):
    return tela_resultados(session)


@rotas("/resultados/medir")
def post(session):
    seed = (jogos.obter(session) or Jogo()).seed
    return tela_resultados(session, MedidorDeDesempenho(seed).medir())


# --- Instruções ------------------------------------------------------------------------------------

INSTRUCOES = {
    1: "Monte a chave de ordenação (até 3 campos) e escolha Bubble, Merge ou Quick Sort. A auditoria "
       "verifica se nenhum registro foi perdido e se a ordem é zona → seção → horário.",
    2: "Mova as evidências entre a fila de entrada, a pilha temporária, a custódia e a quarentena. "
       "Só válidas entram na custódia, sempre em ordem de horário. Ações podem ser desfeitas.",
    3: "Clique nos sistemas vizinhos para se mover. Cada canal custa 1 crédito; algumas portas exigem "
       "pistas encontradas pelo caminho. Movimentos podem ser desfeitos.",
    4: "Escolha os componentes da chave de estado e acompanhe a ÍRIS explorando o mapa. Depois, "
       "consulte o cofre por um estado visitado e outro nunca visitado.",
    5: "Escolha uma zona e conduza a auditoria completa: organização, conferência, triagem e rota. "
       "No fim, o relatório refaz todas as verificações e o solver compara BFS e DFS.",
}


@rotas("/instrucoes")
def get():
    return pagina(
        "Instruções",
        H1("Instruções"),
        iris("Você é Analista de Integridade de Dados. Recupere os cinco selos de auditoria, uma fase "
             "por vez, e abra o Cofre de Verificação."),
        H2("Fases"),
        Ul(*[Li(Span(f"Fase {n} — {TITULOS_DAS_FASES[n]}: ", cls="ok"), texto) for n, texto in INSTRUCOES.items()]),
        H2("Regras gerais"),
        Ul(
            Li("As fases são liberadas em sequência, sem volta: só se avança com o selo da fase atual."),
            Li("\"Reiniciar fase\" recomeça só a fase atual e remove o selo dela."),
            Li("\"Nova partida\", no menu, volta à Fase 1 sem selos. A seed reproduz a mesma partida."),
            Li("\"Resolver\" demonstra o modo automático (BFS e DFS) fora da campanha."),
            Li("Todos os nomes, registros e resultados são fictícios. O jogo não favorece nenhuma opção."),
        ),
        P(A("Voltar ao menu", href="/")),
    )
