"""Interface web mínima (protótipo da Etapa 4).

Objetivo: validar o fluxo completo navegador → regras → feedback, sem preocupação visual.
Usa formulários HTML simples (sem JavaScript), de modo que o jogo funciona mesmo sem acesso
à internet: os scripts padrão do FastHTML, carregados de CDN, estão desativados.
"""

from __future__ import annotations

import uuid

from fasthtml.common import (
    A,
    Button,
    Div,
    Form,
    H1,
    H2,
    Label,
    Li,
    Option,
    P,
    Select,
    Table,
    Tbody,
    Td,
    Th,
    Thead,
    Titled,
    Tr,
    Ul,
    fast_app,
)

from urna.core.ordenacao import ORDENADORES
from urna.game.fase1 import Fase1, JogadaFase1
from urna.game.jogo import Jogo

app, rt = fast_app(default_hdrs=False, pico=False, title="Urna Lógica", key_fname=".sesskey")


class RepositorioDeJogos:
    """Mantém em memória uma partida por sessão de navegador."""

    CHAVE_SESSAO = "id_jogo"

    def __init__(self) -> None:
        self._jogos: dict[str, Jogo] = {}

    def obter(self, session: dict) -> Jogo:
        id_jogo = session.get(self.CHAVE_SESSAO)
        if id_jogo not in self._jogos:
            id_jogo = uuid.uuid4().hex
            session[self.CHAVE_SESSAO] = id_jogo
            self._jogos[id_jogo] = Jogo()
        return self._jogos[id_jogo]

    def encerrar(self, session: dict) -> None:
        self._jogos.pop(session.pop(self.CHAVE_SESSAO, None), None)


jogos = RepositorioDeJogos()


# --- Menu principal (RF01) ------------------------------------------------------------


@rt("/")
def get():
    return Titled(
        "Urna Lógica: O Enigma da Eleição de Verídia",
        Ul(
            Li(A("Jogar", href="/fase1")),
            Li(A("Resolver", href="/em-construcao")),
            Li(A("Instruções", href="/em-construcao")),
            Li(A("Resultados", href="/em-construcao")),
            Li(A("Sair", href="/sair")),
        ),
    )


@rt("/em-construcao")
def get():
    return Titled("Em construção", P(A("Voltar ao menu", href="/")))


@rt("/sair")
def get(session):
    jogos.encerrar(session)
    return Titled("Até logo, Analista.", P(A("Voltar ao menu", href="/")))


# --- Fase 1 ----------------------------------------------------------------------------


@rt("/fase1")
def get(session):
    return pagina_fase1(jogos.obter(session).fase1)


@rt("/fase1/ordenar")
def post(session, criterio1: str = "", criterio2: str = "", criterio3: str = "", algoritmo: str = ""):
    fase = jogos.obter(session).fase1
    campos = tuple(c for c in (criterio1, criterio2, criterio3) if c)
    return pagina_fase1(fase, fase.ordenar(campos, algoritmo))


@rt("/fase1/reiniciar")
def post(session):
    fase = jogos.obter(session).fase1
    fase.reiniciar()
    return pagina_fase1(fase)


def pagina_fase1(fase: Fase1, jogada: JogadaFase1 | None = None):
    return Div(
        H1("Fase 1 — O Arquivo Embaralhado"),
        P(
            "Alerta: o arquivo de registros chegou fora de ordem. A auditoria só aceita o lote "
            "ordenado por zona, depois por seção e, em caso de empate, por horário."
        ),
        P(f"Seed: {fase.seed} · Selo da Ordem: {'conquistado' if fase.selo else 'pendente'}"),
        tabela_registros(fase),
        formulario_ordenacao(fase),
        feedback(jogada) if jogada else "",
        Form(Button("Reiniciar fase"), method="post", action="/fase1/reiniciar"),
        P(A("Voltar ao menu", href="/")),
    )


def tabela_registros(fase: Fase1):
    cabecalho = ("#", "Identificador", "Zona", "Seção", "Opção", "Horário", "Situação")
    linhas = [
        Tr(Td(i), Td(r.id_registro), Td(r.zona), Td(r.secao), Td(r.opcao), Td(r.horario), Td(r.status.value))
        for i, r in enumerate(fase.lista, start=1)
    ]
    return Table(Thead(Tr(*[Th(c) for c in cabecalho])), Tbody(*linhas), border="1")


def formulario_ordenacao(fase: Fase1):
    def seletor_campo(nome: str, obrigatorio: bool):
        vazio = [] if obrigatorio else [Option("(nenhum)", value="")]
        opcoes = [Option(rotulo, value=campo) for campo, rotulo in fase.CAMPOS_ORDENAVEIS.items()]
        return Select(*vazio, *opcoes, name=nome)

    return Form(
        H2("Ordenar"),
        Label("1º critério: ", seletor_campo("criterio1", obrigatorio=True)),
        Label(" 2º critério: ", seletor_campo("criterio2", obrigatorio=False)),
        Label(" 3º critério: ", seletor_campo("criterio3", obrigatorio=False)),
        Label(" Algoritmo: ", Select(*[Option(nome, value=nome) for nome in ORDENADORES], name="algoritmo")),
        Button("Ordenar"),
        method="post",
        action="/fase1/ordenar",
    )


def feedback(jogada: JogadaFase1):
    if not jogada.acao:
        return Div(H2("Ação recusada"), P(jogada.acao.mensagem))
    o = jogada.ordenacao
    itens = [
        P(f"Algoritmo: {o.algoritmo} · Comparações: {o.comparacoes} · "
          f"Movimentações: {o.movimentacoes} · Tempo: {o.tempo_ms:.3f} ms"),
        P(jogada.integridade.mensagem),
        P(jogada.ordem.mensagem),
    ]
    if jogada.dica:
        itens.append(P(f"ÍRIS: {jogada.dica}"))
    if jogada.selo_conquistado_agora:
        itens.append(P("Selo da Ordem conquistado!"))
    return Div(H2("Resultado da auditoria"), *itens)
