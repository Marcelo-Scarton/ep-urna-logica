"""Editor de mapas (bônus, seção 18): montar, verificar pelo solver, testar e salvar mapas em JSON.

Fica fora da campanha: usa o editor da sessão (``sessao.editores``), nunca a partida.
"""

from __future__ import annotations

from fasthtml.common import (
    H1,
    H2,
    H3,
    A,
    APIRouter,
    Button,
    Div,
    Input,
    Label,
    Li,
    Option,
    P,
    Response,
    Select,
    Span,
    Textarea,
    Ul,
)
from starlette.datastructures import UploadFile

from urna.core.estado import Estado
from urna.game.editor import CREDITOS_MAXIMOS, MODELOS, EditorDeMapas, Verificacao
from urna.game.navegacao import JogadaMapa, NavegacaoNoMapa
from urna.web.componentes import (
    acao,
    formulario,
    iris,
    mensagem,
    nome_da_pista,
    pagina,
    resultado,
)
from urna.web.mapa_svg import desenhar_mapa
from urna.web.paineis import painel_mapa, resultado_mapa, tabela, tabela_solver
from urna.web.sessao import editores

rotas = APIRouter()


def tela_editor(editor: EditorDeMapas, retorno=None):
    verificacao = editor.verificar()
    return pagina(
        "Editor de mapas",
        H1("Editor de mapas"),
        iris("Aqui você monta um mapa novo sem alterar o código: sistemas, canais, pistas, portas e "
             "créditos. A cada mudança eu verifico o mapa com o solver (BFS, DFS e A*) e digo se ele "
             "tem solução. Depois é possível percorrê-lo na área de testes e salvá-lo em JSON.",
             "O editor não altera a partida nem as cinco fases da campanha."),
        resultado_mapa(retorno) if isinstance(retorno, JogadaMapa) else resultado(retorno),
        modelos(),
        Div(
            Div(H2(editor.mapa.nome), estado_da_verificacao(verificacao), previa(editor, verificacao),
                cls="painel"),
            Div(partida(editor), sistemas(editor), canais(editor), cls="lateral"),
            cls="layout-editor",
        ),
        solver(verificacao),
        area_de_testes(editor),
        salvar_e_carregar(editor),
        ativo="editor",
    )


# --- Partes da tela ------------------------------------------------------------------------------


def modelos():
    return Div(
        Span("Começar de um modelo: ", cls="apagado"),
        *[acao(nome, "/editor/modelo", modelo=chave,
               confirmar="Carregar o modelo substitui o mapa em edição. Continuar?")
          for chave, (nome, _) in MODELOS.items()],
        cls="controles",
    )


def estado_da_verificacao(verificacao: Verificacao):
    if verificacao.problemas:
        return Div(mensagem("O mapa ainda não pode ser verificado:", "erro"),
                   Ul(*[Li(p) for p in verificacao.problemas], cls="problemas"))
    return mensagem(verificacao.diagnostico, "ok" if verificacao.aprovado else "alerta")


def previa(editor: EditorDeMapas, verificacao: Verificacao):
    """O mapa desenhado (se a estrutura estiver certa), só para consulta."""
    cenario = editor.mapa.cenario()
    if cenario is None:
        return P("A prévia do mapa aparece quando a estrutura estiver correta.", cls="apagado")
    navegacao = NavegacaoNoMapa(cenario.grafo, Estado(editor.mapa.origem, frozenset(), editor.mapa.creditos),
                                editor.mapa.destino)
    return Div(
        desenhar_mapa(navegacao, "", mostrar_pistas=True, clicavel=False),
        P(f"Partida em {editor.mapa.origem} (destacada), chegada em {editor.mapa.destino}, "
          f"{editor.mapa.creditos} créditos; cada canal custa 1. Acima de cada sistema: a pista que ele "
          "oferece ou, com 🔒, a que a porta exige.", cls="apagado dica"),
    )


def partida(editor: EditorDeMapas):
    mapa = editor.mapa
    ids = [s.id for s in mapa.sistemas]

    def seletor(nome: str, escolhido: str):
        return Select(*[Option(i, value=i, selected=i == escolhido) for i in ids], name=nome)

    return Div(
        H3("Partida, chegada e créditos"),
        formulario(
            "/editor/partida",
            Label("Nome do mapa", Input(type="text", name="nome", value=mapa.nome, maxlength="60")),
            Div(Label("Partida", seletor("origem", mapa.origem)), Label("Chegada", seletor("destino", mapa.destino)),
                Label("Créditos", Input(type="number", name="creditos", value=str(mapa.creditos), min="1",
                                        max=str(CREDITOS_MAXIMOS))),
                cls="linha-form"),
            Button("Salvar"),
        ),
        cls="painel",
    )


def sistemas(editor: EditorDeMapas):
    linhas = [
        (s.id, s.nome, nome_da_pista(s.pista) if s.pista else "—",
         ", ".join(nome_da_pista(p) for p in s.exige) or "—",
         acao("Remover", "/editor/remover-sistema", classe="discreto pequeno", id_sistema=s.id))
        for s in editor.mapa.sistemas
    ]
    return Div(
        H3(f"Sistemas ({len(editor.mapa.sistemas)})"),
        tabela(("Id", "Nome", "Oferece a pista", "A porta exige", ""), linhas),
        H3("Acrescentar ou alterar um sistema"),
        P("Use um id existente para alterar aquele sistema. Pistas: letras minúsculas, números e _ "
          "(ex.: chave_azul). A porta pode exigir várias pistas, separadas por vírgula.", cls="apagado dica"),
        formulario(
            "/editor/sistema",
            Div(Label("Id", Input(type="text", name="id_sistema", required=True, maxlength="4", placeholder="ex.: K", size="5")),
                Label("Nome", Input(type="text", name="nome", placeholder="ex.: Cofre Leste")),
                cls="linha-form"),
            Div(Label("Oferece a pista", Input(type="text", name="pista", placeholder="opcional")),
                Label("A porta exige", Input(type="text", name="exige", placeholder="opcional, ex.: chave_azul")),
                cls="linha-form"),
            Button("Salvar sistema"),
        ),
        cls="painel",
    )


def canais(editor: EditorDeMapas):
    ids = [s.id for s in editor.mapa.sistemas]
    lista = [Li(Span(f"{a} – {b}", cls="mono"),
                acao("Remover", "/editor/remover-canal", classe="discreto pequeno", a=a, b=b))
             for a, b in editor.mapa.canais]
    return Div(
        H3(f"Canais ({len(editor.mapa.canais)})"),
        Ul(*lista, cls="lista-canais") if lista else P("Nenhum canal.", cls="vazio"),
        formulario(
            "/editor/canal",
            Div(Label("De", Select(*[Option(i, value=i) for i in ids], name="a")),
                Label("Para", Select(*[Option(i, value=i) for i in ids], name="b")),
                Button("Ligar"), cls="linha-form"),
        ),
        cls="painel",
    )


def solver(verificacao: Verificacao):
    if verificacao.comparacao is None:
        return ""
    return Div(
        H2("Verificação pelo solver"),
        P("BFS, DFS e A* com as mesmas regras do jogo e os créditos definidos.", cls="apagado"),
        tabela_solver(verificacao.comparacao),
        acao("Testar o mapa", "/editor/testar", classe="principal") if verificacao.aprovado else "",
    )


def area_de_testes(editor: EditorDeMapas):
    if editor.teste is None:
        return ""
    chegada = (mensagem(f"Chegou ao destino gastando {editor.teste.creditos_gastos} créditos. O mapa funciona!",
                        "ok") if editor.teste.chegou else "")
    return Div(
        H2("Área de testes"),
        P("Percorra o mapa com as regras das Fases 3 e 5. Mudar o mapa fecha a área de testes.", cls="apagado"),
        chegada,
        painel_mapa(editor.teste, "/editor/mover", "/editor/desfazer", mostrar_pistas=True),
        id="area-de-testes",
    )


def salvar_e_carregar(editor: EditorDeMapas):
    return Div(
        H2("Salvar e carregar"),
        P(A("Baixar o mapa em JSON", href="/editor/mapa.json", download="mapa.json", cls="botao"),
          cls="controles"),
        formulario(
            "/editor/json",
            P("Para carregar, escolha um arquivo .json salvo antes ou cole o conteúdo abaixo. O mapa em "
              "edição é substituído.", cls="apagado dica"),
            Input(type="file", name="arquivo", accept=".json,application/json"),
            Textarea(name="texto", rows="8", placeholder=editor.mapa.para_json()[:400] + "\n…", cls="mono"),
            Button("Carregar mapa"),
            enctype="multipart/form-data", hx_encoding="multipart/form-data",
        ),
        cls="painel",
    )


# --- Rotas -----------------------------------------------------------------------------------------


def com_editor(session, executar=None):
    editor = editores.obter(session)
    return tela_editor(editor, executar(editor) if executar else None)


@rotas("/editor")
def get(session):
    return com_editor(session)


@rotas("/editor/modelo")
def post(session, modelo: str = ""):
    return com_editor(session, lambda e: e.carregar_modelo(modelo))


@rotas("/editor/sistema")
def post(session, id_sistema: str = "", nome: str = "", pista: str = "", exige: str = ""):
    return com_editor(session, lambda e: e.salvar_sistema(id_sistema, nome, pista, tuple(exige.split(","))))


@rotas("/editor/remover-sistema")
def post(session, id_sistema: str = ""):
    return com_editor(session, lambda e: e.remover_sistema(id_sistema))


@rotas("/editor/canal")
def post(session, a: str = "", b: str = ""):
    return com_editor(session, lambda e: e.conectar(a, b))


@rotas("/editor/remover-canal")
def post(session, a: str = "", b: str = ""):
    return com_editor(session, lambda e: e.desconectar(a, b))


@rotas("/editor/partida")
def post(session, nome: str = "", origem: str = "", destino: str = "", creditos: int = 0):
    return com_editor(session, lambda e: e.definir_partida(nome, origem, destino, creditos))


@rotas("/editor/json")
async def post(session, arquivo: UploadFile | None = None, texto: str = ""):
    if isinstance(arquivo, UploadFile) and arquivo.filename:
        texto = (await arquivo.read()).decode("utf-8", errors="replace")
    return com_editor(session, lambda e: e.carregar_json(texto))


@rotas("/editor/mapa.json")
def get(session):
    editor = editores.obter(session)
    return Response(editor.mapa.para_json(), media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="mapa.json"'})


@rotas("/editor/testar")
def post(session):
    return com_editor(session, lambda e: e.testar())


@rotas("/editor/mover")
def post(session, destino: str = ""):
    return com_editor(session, lambda e: e.mover(destino))


@rotas("/editor/desfazer")
def post(session):
    return com_editor(session, lambda e: e.desfazer())
