"""Telas fora da campanha: Resolver (modo automático), Resultados e Instruções."""

from __future__ import annotations

from fasthtml.common import (
    H1,
    H2,
    H3,
    A,
    APIRouter,
    Button,
    Div,
    Li,
    Ol,
    P,
    Section,
    Span,
    Strong,
    Ul,
)

from urna.core.medicao import MedidorDeDesempenho
from urna.core.resultado import ResultadoAcao
from urna.game.jogador_automatico import (
    FaseAutomatica,
    JogadorAutomatico,
    PartidaAutomatica,
)
from urna.game.jogo import Jogo
from urna.web.componentes import expansivel, formulario, iris, nome_da_pista, pagina, resultado
from urna.web.narrativa import (
    INSTRUCOES_DAS_FASES,
    POR_QUE_BFS_E_DFS,
    TITULOS_DAS_FASES,
)
from urna.web.paineis import tabela, tabela_solver
from urna.web.telas.busca import visualizador_de_busca
from urna.web.sessao import jogos
from urna.web.telas.fase5 import relatorio

rotas = APIRouter()

# --- Resolver (modo automático) --------------------------------------------------------------------


def tela_resolver(partida: PartidaAutomatica | None = None):
    zona = JogadorAutomatico.zona_da_seed(Jogo.SEED_PADRAO)
    return pagina(
        "Resolver",
        H1("Resolver — modo automático"),
        iris("No modo automático eu jogo a partida inteira sozinha, com as mesmas regras do modo manual. "
             "Cada fase é resolvida por busca: não existe sequência de jogadas guardada no código.",
             f"Os dados são os mesmos da sua partida; na Fase 5, analiso a zona {zona}."),
        formulario("/resolver",
                   Button("Executar o modo automático", cls="principal"),
                   Span("Jogando… (cerca de 1 segundo)", cls="carregando"),
                   hx_indicator="this"),
        resultado_automatico(partida) if partida else "",
        H2("Por que BFS, DFS e A*?"),
        Ul(*[Li(t) for t in POR_QUE_BFS_E_DFS]),
        ativo="resolver",
    )


def resultado_automatico(partida: PartidaAutomatica):
    linhas = [(A(f"Fase {f.numero}", href=f"#fase-auto-{f.numero}"), TITULOS_DAS_FASES[f.numero], f.resumo,
               f.estados_explorados, f"{f.tempo_ms:.1f}", "✓" if f.selo else "✗") for f in partida.fases]
    conclusao = (f"Conquistei os cinco selos e abri o Cofre de Verificação em {partida.tempo_total_ms:.0f} ms."
                 if partida.concluida else
                 f"Parei na Fase {partida.fases[-1].numero}: as regras não concederam o selo.")
    relatorio_final = partida.jogo.fase5.relatorio
    return Div(
        H2(f"Partida automática · zona {partida.zona} na Fase 5"),
        resultado(ResultadoAcao(partida.concluida, conclusao)),
        tabela(("Fase", "Título", "Como resolvi", "Estados explorados", "Tempo (ms)", "Selo"), linhas),
        H2("Jogadas, fase a fase"),
        P("Cada item é uma ação feita na partida pelos mesmos métodos do modo manual, seguida da "
          "resposta do próprio jogo.", cls="apagado"),
        *[jogadas_da_fase(f) for f in partida.fases],
        H2("BFS × DFS × A* em dois cenários"),
        P("O mapa da Fase 3 (8 sistemas) e o da Fase 5 (12 sistemas, com laudos exigidos) têm tamanho e "
          "dificuldade diferentes. Nas duas fases joguei a rota da BFS, que é a mais curta; o A* entra só na comparação.", cls="apagado"),
        *[comparacao_no_mapa(c) for c in partida.comparacoes],
        relatorio(relatorio_final, partida.jogo.fase5.selo, com_busca=False) if relatorio_final else "",
    )


def jogadas_da_fase(fase: FaseAutomatica):
    selo = Jogo.SELOS[fase.numero - 1]
    buscas = [(nome, "sim" if b.encontrou else "não", b.estados_explorados, f"{b.tempo_ms:.2f}")
              for nome, b in fase.buscas]
    return Section(
        Div(H3(f"Fase {fase.numero} — {TITULOS_DAS_FASES[fase.numero]}"),
            Span(f"✓ {selo}" if fase.selo else f"✗ sem o {selo}", cls="etiqueta " + ("ok" if fase.selo else "erro")),
            cls="cabecalho-fase-auto"),
        P(Strong("Como resolvi: "), fase.estrategia),
        Ol(*[Li(a) for a in fase.acoes], cls="lista-jogadas"),
        expansivel("Buscas executadas", tabela(("Busca", "Achou", "Estados explorados", "Tempo (ms)"), buscas),
                   detalhe=f"{len(fase.buscas)} {'busca' if len(fase.buscas) == 1 else 'buscas'}, "
                           f"{fase.estados_explorados} estados explorados, {fase.tempo_ms:.1f} ms"),
        id=f"fase-auto-{fase.numero}",
        cls="painel fase-auto",
    )


def comparacao_no_mapa(comparacao):
    cenario = comparacao.cenario
    exigidas = ", ".join(nome_da_pista(p) for p in sorted(cenario.grafo.vertice(cenario.destino).exige)) or "—"
    return Div(
        H3(cenario.nome),
        P(f"Créditos: {cenario.inicial.creditos} · exigências do destino: {exigidas}", cls="apagado"),
        tabela_solver(comparacao),
        visualizador_de_busca(cenario),
    )


@rotas("/resolver")
def get():
    return tela_resolver()


@rotas("/resolver")
def post():
    return tela_resolver(JogadorAutomatico().jogar(Jogo.SEED_PADRAO))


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
        ativo="resultados",
    )


def progresso(jogo: Jogo | None):
    if jogo is None:
        return P("Nenhuma partida em andamento nesta sessão.", cls="apagado")
    linhas = [(f"Fase {n}", TITULOS_DAS_FASES[n], nome, "✓" if fase.selo else "—")
              for n, (nome, fase) in enumerate(zip(Jogo.SELOS, jogo.fases), start=1)]
    extra = [P(A("Ver o relatório da Fase 5", href="/fase5"))] if jogo.fase5.relatorio else []
    return Div(P(f"Analista {jogo.codinome}", cls="mono"),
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



@rotas("/instrucoes")
def get():
    return pagina(
        "Instruções",
        H1("Instruções"),
        iris("Você é Analista de Integridade de Dados. Recupere os cinco selos de auditoria, uma fase "
             "por vez, e abra o Cofre de Verificação."),
        H2("Fases"),
        Ul(*[Li(Span(f"Fase {n} — {TITULOS_DAS_FASES[n]}: ", cls="ok"), texto) for n, texto in INSTRUCOES_DAS_FASES.items()]),
        H2("Regras gerais"),
        Ul(
            Li("As fases são liberadas em sequência, sem volta: só se avança com o selo da fase atual."),
            Li("\"Reiniciar fase\" recomeça só a fase atual e remove o selo dela. Nas Fases 2 e 3 (e no mapa "
               "da Fase 5), \"Desfazer\" volta uma ação de cada vez."),
            Li("Uma ação inválida nunca estraga a partida: é recusada, com a explicação da regra. Se não houver "
               "mais saída (impasse), a ÍRIS avisa: use Desfazer ou Reiniciar fase."),
            Li("\"Nova partida\", na tela Início, descarta a partida atual e recomeça na Fase 1, sem selos "
               "(o jogo pede confirmação)."),
            Li("Todos os nomes, registros e resultados são fictícios. O jogo não favorece nenhuma opção."),
        ),
        H2("Outros menus"),
        Ul(
            Li(Span("Resultados: ", cls="ok"), "os selos da sua partida, o relatório da Fase 5 e a medição do "
               "desempenho das ordenações (Bubble, Merge e Quick Sort) em lotes maiores."),
            Li(Span("Resolver: ", cls="ok"), "a ÍRIS joga as cinco fases sozinha, por busca, e mostra as jogadas, "
               "as métricas e a comparação BFS × DFS × A*, com a árvore de busca passo a passo."),
            Li(Span("Editor: ", cls="ok"), "monte um mapa novo (sistemas, canais, pistas, portas e créditos); o "
               "solver diz se ele tem solução, e você pode percorrê-lo numa área de testes e salvá-lo em JSON. "
               "O editor não altera a partida."),
        ),
        ativo="instrucoes",
    )
