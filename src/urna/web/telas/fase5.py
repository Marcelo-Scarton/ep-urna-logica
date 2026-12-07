"""Tela da Fase 5: pipeline lote → organização → triagem → mapa → relatório."""

from __future__ import annotations

from fasthtml.common import H2, H3, A, APIRouter, B, Button, Div, Input, Li, P, Span, Ul

from urna.core.registro import Motivo, Status
from urna.core.resultado import ResultadoAcao
from urna.game.organizacao import JogadaOrdenacao
from urna.game.fase5 import Etapa, Fase5, Relatorio, ResumoDoLote
from urna.game.jogo import Jogo
from urna.web.componentes import expansivel, formulario, iris, mensagem, nome_da_pista, pagina, resultado, titulo_da_fase
from urna.web.narrativa import ABERTURAS_DAS_FASES, COFRE_ABERTO, FASE5_ETAPAS
from urna.web.paineis import (
    formulario_ordenacao,
    painel_mapa,
    painel_triagem,
    resultado_mapa,
    resultado_ordenacao,
    resultado_triagem,
    sequencia,
    tabela,
    tabela_registros,
    tabela_solver,
)
from urna.web.telas.busca import visualizador_de_busca
from urna.web.sessao import com_fase

rotas = APIRouter()

NOME_DO_MOTIVO = {  # (singular, plural)
    Motivo.ID_DUPLICADO: ("identificador duplicado", "identificadores duplicados"),
    Motivo.OPCAO_INEXISTENTE: ("opção inexistente", "opções inexistentes"),
}


def agir(jogo: Jogo, executar):
    """Executa a ação; se ela concluir a etapa, a próxima tela mostra só a mensagem principal
    (o retorno detalhado pertence à etapa anterior)."""
    antes = jogo.fase5.etapa
    retorno = executar(jogo.fase5)
    if jogo.fase5.etapa is antes:
        return tela_fase5(jogo, retorno)
    return tela_fase5(jogo, transicao=mensagem_principal(retorno))


def mensagem_principal(retorno) -> ResultadoAcao:
    if isinstance(retorno, ResultadoAcao):
        return retorno
    if isinstance(retorno, JogadaOrdenacao):
        return ResultadoAcao.aceito(f"{retorno.ordem.mensagem} Registros conferidos.")
    return retorno.acao


def tela_fase5(jogo: Jogo, retorno=None, transicao: ResultadoAcao | None = None):
    fase = jogo.fase5
    corpo = {
        Etapa.LOTE: etapa_lote,
        Etapa.ORGANIZACAO: etapa_organizacao,
        Etapa.TRIAGEM: etapa_triagem,
        Etapa.MAPA: etapa_mapa,
        Etapa.CONCLUIDA: etapa_relatorio,
    }[fase.etapa]
    return pagina(
        "Fase 5",
        titulo_da_fase(5),
        iris(*ABERTURAS_DAS_FASES[5]) if fase.etapa is Etapa.LOTE else "",
        trilha_de_etapas(fase),
        resultado(transicao),
        corpo(fase, retorno),
        jogo=jogo,
    )


def trilha_de_etapas(fase: Fase5):
    ordem = list(Etapa)
    atual = ordem.index(fase.etapa)
    return Div(
        *[Span(e.value, cls="feita" if i < atual or fase.etapa is Etapa.CONCLUIDA else "atual" if i == atual else "")
          for i, e in enumerate(ordem)],
        cls="etapas",
    )


def etapa_lote(fase: Fase5, retorno):
    """Um cartão por lote, do desafio menor para o maior: o que muda é o que a pessoa vê antes."""
    return Div(
        iris(FASE5_ETAPAS["LOTE"]),
        resultado(retorno),
        Div(*[cartao_do_lote(r) for r in fase.lotes_disponiveis()], cls="lotes"),
    )


CLASSE_DO_NIVEL = {"básico": "basico", "intermediário": "intermediario", "avançado": "avancado"}


def cartao_do_lote(r: ResumoDoLote):
    secoes = r.secoes_com_laudo
    laudos = f"{len(secoes)} laudo{'s' if len(secoes) > 1 else ''}"
    nomes = " e ".join(", ".join(map(str, secoes)).rsplit(", ", 1))
    return Div(
        Div(H3(f"Lote da Zona {r.zona}"), Span(f"desafio {r.dificuldade}", cls=f"nivel {CLASSE_DO_NIVEL[r.dificuldade]}"),
            cls="lote-topo"),
        Ul(
            Li(f"{r.registros} registros, {r.alertas} com alerta da falha de sincronização"),
            Li(B(laudos), f" a coletar no mapa ({'seções' if len(secoes) > 1 else 'seção'} {nomes})"),
            Li(f"rota mínima até o Centro de Validação: {r.custo_minimo} travessias"),
            cls="lote-dados",
        ),
        formulario("/fase5/zona", Input(type="hidden", name="zona", value=r.zona),
                   Button("Auditar este lote", cls="principal")),
        cls="painel lote",
    )


def etapa_organizacao(fase: Fase5, jogada):
    return Div(
        iris(FASE5_ETAPAS["ORGANIZACAO"]),
        formulario_ordenacao("/fase5/ordenar", fase.organizador),
        resultado_ordenacao(jogada),
        H2(f"Lote da zona {fase.zona}"),
        tabela_registros(fase.organizador.lista),
    )


def etapa_triagem(fase: Fase5, jogada):
    divergentes = [r for r in fase.organizador.lista if r.status is Status.DIVERGENTE]
    return Div(
        iris(FASE5_ETAPAS["TRIAGEM"]),
        expansivel("Conferência do lote", tabela_registros(fase.organizador.lista),
                   detalhe=f"{len(divergentes)} divergências; tabela com todos os registros"),
        resultado_triagem(jogada),
        painel_triagem(fase.triagem, "/fase5/triar", jogada),
    )


def etapa_mapa(fase: Fase5, jogada):
    exigidos = ", ".join(f"laudo S{s}" for s in fase.secoes_exigidas)
    return Div(
        iris(FASE5_ETAPAS["MAPA"], f"Laudos exigidos no Centro de Validação: {exigidos}. "
                                   f"Créditos: {fase.cenario.inicial.creditos}."),
        resultado_mapa(jogada),
        painel_mapa(fase.navegacao, "/fase5/mover", "/fase5/desfazer", mostrar_pistas=True),
    )


def etapa_relatorio(fase: Fase5, _retorno):
    return Div(relatorio(fase.relatorio, fase.selo), fim_da_campanha() if fase.selo else "")


def fim_da_campanha():
    """Próximos passos depois do último selo: a partida não tem mais fases."""
    return Div(
        H3("E agora?"),
        P("A campanha terminou. Você pode comparar o seu desempenho, ver a ÍRIS jogar sozinha, montar um "
          "mapa novo ou recomeçar.", cls="apagado"),
        Div(A("Ver os resultados", href="/resultados", cls="botao principal"),
            A("Ver a ÍRIS jogar (Resolver)", href="/resolver", cls="botao"),
            A("Montar um mapa (Editor)", href="/editor", cls="botao"),
            A("Nova partida", href="/novo", cls="botao"),
            cls="controles"),
        cls="painel",
    )


def relatorio(r: Relatorio, selo: bool, com_busca: bool = True):
    """As seis seções do relatório. ``com_busca``: inclui a busca passo a passo (o Resolver já a
    mostra junto da comparação do mesmo mapa; o mesmo visualizador não pode aparecer duas vezes)."""
    divergencias = ", ".join(f"{qtd} {NOME_DO_MOTIVO[motivo][qtd > 1]}" for motivo, qtd in r.divergentes_por_motivo.items())
    bfs = r.solver.bfs
    return Div(
        H2("Relatório de consistência"),
        H3("1. Lote"),
        tabela(("Zona", "Registros", "Conferidos", "Divergentes"),
               [(r.zona, r.total, r.conferidos, divergencias)]),
        H3("2. Totais por opção (registros conferidos, na ordem do código)"),
        tabela([f"Opção {o}" for o in r.totais_por_opcao], [tuple(r.totais_por_opcao.values())]),
        P("Os totais são apresentados sem classificação: a auditoria verifica a consistência dos "
          "dados, não o resultado.", cls="apagado"),
        H3("3. Evidências"),
        P("Custódia (ordem de horário):", cls="apagado"), sequencia(r.custodia),
        P("Quarentena (ordenada por horário com Merge Sort):", cls="apagado"), sequencia(r.quarentena, "·"),
        H3("4. Rota percorrida"),
        tabela(("Caminho", "Créditos gastos", "Laudos coletados"),
               [(" → ".join(r.caminho), r.creditos_gastos, ", ".join(nome_da_pista(p) for p in r.laudos))]),
        H3("5. Solver (mesmo cenário, mesmas regras)"),
        iris(f"A rota percorrida custou {r.creditos_gastos} créditos. Minha BFS encontrou uma de {bfs.custo}, "
             f"e a DFS uma de {r.solver.dfs.custo}.",
             f"O A*, guiado por uma estimativa do que falta, achou uma de {r.solver.aestrela.custo} explorando "
             f"{r.solver.aestrela.estados_explorados} situações, contra {bfs.estados_explorados} da BFS."),
        tabela_solver(r.solver),
        visualizador_de_busca(r.solver.cenario) if com_busca else "",
        H3("6. Veredito"),
        tabela(("Verificação", "Resultado", "Detalhe"),
               [(c, "✓" if v.ok else "✗", v.mensagem) for c, v in r.verificacoes.items()]),
        mensagem(r.veredito, "ok" if r.consistente else "erro"),
        Div(mensagem("Selo da Verificação conquistado!", "selo-novo"), iris(COFRE_ABERTO)) if selo else "",
    )


@rotas("/fase5")
def get(session):
    return com_fase(session, 5, tela_fase5)


@rotas("/fase5/zona")
def post(session, zona: int = 0):
    return com_fase(session, 5, lambda jogo: agir(jogo, lambda f: f.escolher_zona(zona)))


@rotas("/fase5/ordenar")
def post(session, criterio1: str = "", criterio2: str = "", criterio3: str = "", algoritmo: str = ""):
    campos = tuple(c for c in (criterio1, criterio2, criterio3) if c)
    return com_fase(session, 5, lambda jogo: agir(jogo, lambda f: f.ordenar(campos, algoritmo)))


@rotas("/fase5/triar")
def post(session, acao: str = ""):
    return com_fase(session, 5, lambda jogo: agir(jogo, lambda f: f.triar(acao)))


@rotas("/fase5/mover")
def post(session, destino: str = ""):
    return com_fase(session, 5, lambda jogo: agir(jogo, lambda f: f.mover(destino)))


@rotas("/fase5/desfazer")
def post(session):
    return com_fase(session, 5, lambda jogo: agir(jogo, lambda f: f.desfazer_movimento()))
